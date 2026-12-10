"""P506 head-only experiment, signed row extrema, source and mesh comparison."""
import json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d
from PIL import Image,ImageDraw
R=Path("work/p506");M=R/"measure";O=R/"result";O.mkdir(parents=True,exist_ok=True)
D=json.loads((M/"measurements.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(R/"prior/p504/bald/P502_bald_review.blend"))
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"]
parts=[o for o in sc.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
def get(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    p=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices]);f=[tuple(x.vertices) for x in me.polygons];ev.to_mesh_clear();return p,f
V,F=get(skin);lo=V.min(0);hi=V.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)/2
N=2561;z=np.linspace(0,1,N)
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
dirs={n:np.array([math.cos(a),math.sin(a)]) for n,a in angles.items()}
def profiles(v):
    # Accumulate dense per-row extrema without scanning all vertices for each row.
    t=np.clip(np.rint((hi[2]-v[:,2])/H*(N-1)).astype(int),0,N-1)
    xy=(v[:,:2]-C[:2])/H;out={}
    for n,r in dirs.items():
        p=xy@r;mn=np.full(N,np.inf);mx=np.full(N,-np.inf)
        np.minimum.at(mn,t,p);np.maximum.at(mx,t,p)
        valid=np.isfinite(mn)&np.isfinite(mx)
        # Vertex extrema may under-sample a row; interpolate missing rows only.
        assert valid.sum()>20
        out[n]=np.column_stack([np.interp(z,z[valid],mn[valid]),np.interp(z,z[valid],mx[valid])])
    return out
P=profiles(V);T={};offsets={}
for n in angles:
    t=np.asarray(D[n]["signed"]);assert len(t)==N
    k=(z>.10)&(z<.25)
    offset=float(np.median(P[n][k].mean(1)-t[k].mean(1)))
    T[n]=t+offset;offsets[n]=offset
def metric(v):
    p=profiles(v)
    return {n:float(np.mean(abs(p[n][30:-30]-T[n][30:-30]))) for n in angles}
# Fit signed horizontal position and width jointly across six views.
# Front/back and left/right signs must be kept; no mirror-centering per row.
def field(v):
    p=profiles(v);dx=[];dy=[];sx=[];sy=[]
    for a,b,axis in [("front","back",0),("left_profile","right_profile",1)]:
        r1=T[a]-p[a];r2=T[b]-p[b]
        trans=(r1.mean(1)-r2.mean(1))*.5
        delta=(np.diff(T[a],axis=1).ravel()-np.diff(p[a],axis=1).ravel()+np.diff(T[b],axis=1).ravel()-np.diff(p[b],axis=1).ravel())*.5
        width=(np.diff(p[a],axis=1).ravel()+np.diff(p[b],axis=1).ravel())*.5
        scale=delta/np.maximum(width,.08)
        if axis==0:dx=trans;sx=scale
        else:dy=trans;sy=scale
    p=np.column_stack([dx,dy,sx,sy])
    p=np.clip(p,[-.045,-.06,-.15,-.15],[.045,.06,.15,.15])
    # Shorter smoothing in jaw zone; never use the old 4.5% height window.
    a=gaussian_filter1d(p,12,axis=0,mode="nearest")
    b=gaussian_filter1d(p,4,axis=0,mode="nearest")
    blend=np.clip(1-abs(z-.77)/.16,0,1)
    p=a*(1-blend[:,None])+b*blend[:,None]
    return p*np.clip(np.minimum(z/.025,(1-z)/.025),0,1)[:,None]
def transform(v,p,s):
    q=v.copy();t=(hi[2]-q[:,2])/H
    a=np.column_stack([np.interp(t,z,p[:,j]) for j in range(4)])
    q[:,:2]+=s*(a[:,:2]*H+a[:,2:]*(q[:,:2]-C[:2]));return q
before=metric(V);cur=V.copy();history=[]
for i in range(8):
    p=field(cur);old=float(np.mean(list(metric(cur).values())))
    choices=[]
    for s in (.25,.5,.75,1.):
        q=transform(cur,p,s);m=metric(q);choices.append((float(np.mean(list(m.values()))),s,q))
    new,s,q=min(choices,key=lambda x:x[0])
    if new>=old-1e-6:break
    history.append((p,s));cur=q
    print("P506_FIT",i+1,old,new,flush=True)
for ob in parts:
    mat=np.asarray(ob.matrix_world,float);inv=np.linalg.inv(mat)
    def change(seq):
        a=np.empty(len(seq)*3,np.float32);seq.foreach_get("co",a)
        q=a.reshape(-1,3).astype(float)@mat[:3,:3].T+mat[:3,3]
        for p,s in history:q=transform(q,p,s)
        q=q@inv[:3,:3].T+inv[:3,3];seq.foreach_set("co",q.astype(np.float32).ravel())
    ks=ob.data.shape_keys
    if ks:
        for k in ks.key_blocks:change(k.data)
        a=np.empty(len(ob.data.vertices)*3,np.float32);ks.key_blocks[0].data.foreach_get("co",a);ob.data.vertices.foreach_set("co",a)
    else:change(ob.data.vertices)
    ob.data.update()
bpy.context.view_layer.update();Q,FQ=get(skin);after=metric(Q)
def bvh(v,f):return BVHTree.FromPolygons([Vector(x) for x in v],f,all_triangles=False)
trees=[bvh(V,F),bvh(Q,FQ)]
W=480;panel=Image.new("RGB",(W*3,(W+36)*6),(30,34,40));draw=ImageDraw.Draw(panel)
def overlay(img,t,color):
    dr=ImageDraw.Draw(img);yy=(z+.04)/1.08*(W-1)
    for k in range(2):dr.line(list(zip((.5+t[:,k]/1.08)*(W-1),yy)),fill=color,width=2)
def source(n):
    im=Image.open(M/(n+".png")).convert("RGBA")
    x0,y0,x1,y1=D[n]["bbox"];H0=y1-y0;mid=(x0+x1)/2
    # Use same per-view registered projection as mesh, no anisotropic scaling.
    scale=(W-1)/(1.08*H0);out=Image.new("RGB",(W,W),(35,35,35))
    center=W/2+offsets[n]/1.08*(W-1)
    crop=im.crop((x0,y0,x1+1,y1+1));crop=crop.resize((max(1,round(crop.width*scale)),max(1,round(crop.height*scale))),Image.Resampling.LANCZOS)
    out.paste(crop,(round(center-crop.width/2),round(.04/1.08*(W-1))),crop);overlay(out,T[n],(80,240,140));return out
def render(tree,n):
    a=angles[n];r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0]);dv=Vector(-d)
    im=np.zeros((W,W,3),np.uint8)+35
    for y in range(W):
        zz=hi[2]+.04*H-y/(W-1)*1.08*H
        for x in range(W):
            p=C+r*((x/(W-1)-.5)*1.08*H)+d*2*H;p[2]=zz
            hit,no,_,_=tree.ray_cast(Vector(p),dv,4*H)
            if hit is not None:im[y,x]=np.uint8(np.array([208,174,158])*(.45+.55*abs(no.dot(Vector(d)))))
    q=Image.fromarray(im);overlay(q,T[n],(80,240,140));return q
for i,n in enumerate(angles):
    y=i*(W+36)
    for j,(im,title) in enumerate([(source(n),n+" | source / 2561 rows"),(render(trees[0],n),"Before | MAE %.4f"%before[n]),(render(trees[1],n),"After | MAE %.4f"%after[n])]):
        panel.paste(im,(j*W,y+36));draw.text((j*W+8,y+10),title,fill="white")
panel.save(O/"P506_head_2561_comparison.jpg",quality=95)
# Show all exact measurement coordinates at readable scale, including attachment references.
canvas=Image.new("RGB",(W*3,(W+36)*2),(30,34,40));dr=ImageDraw.Draw(canvas)
for i,key in enumerate(["bald_eyes_open","bald_ear_left","bald_ear_right","assy_hairline_attach","assy_ear_nape_attach","hair_roots"]):
    im=Image.open(M/(key+".png")).convert("RGBA");im.thumbnail((W,W))
    x=i%3*W;y=i//3*(W+36);canvas.paste(im,(x+(W-im.width)//2,y+36+(W-im.height)//2),im);dr.text((x+8,y+10),key+" | reference only",fill="white")
canvas.save(O/"P506_attachment_references.jpg",quality=95)
(O/"audit.json").write_text(json.dumps({"revision":"P506","source_rows":N,"fit_iterations":len(history),"before":before,"after":after,"camera_offset_estimated":offsets,"vertical_landmarks_registered":False,"chin_height_corrected":False,"hair_attachment_calibrated":False,"skin_texture_rebaked":False,"quality_pass":False},indent=2))
print("P506_COMPLETE",before,after,flush=True)
