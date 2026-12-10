"""P507 isolated head review. Manually read landmarks from actual P506
registered 480px source/prior comparison, not a trained landmark detector.
Dense contours retained for verification, never used as jagged row warps.
"""
import json, math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import binary_erosion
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
W=480;S=1.08/(W-1)
# Coordinates read in P506 review tiles, including 36px caption.
# Each row: feature, front source(x,y), profile source(x,y),
# front prior(x,y), profile prior(x,y). Profile is +X view.
rows=[
("crown",(237,54),(234,54),(240,54),(250,55)),
("chin",(239,442),(103,439),(237,431),(120,425)),
("nose_tip",(238,330),(45,329),(241,324),(65,318)),
("mouth",(239,380),(78,378),(240,367),(91,369)),
("eye_R",(291,258),(98,258),(287,255),(118,255)),
("ear_top_R",(373,245),(263,233),(367,245),(270,246)),
("ear_bottom_R",(351,337),(244,330),(356,324),(260,322)),
("ear_center_R",(365,290),(258,280),(369,284),(269,284)),
("jaw_angle_R",(319,391),(183,410),(315,388),(205,406)),
("nape",(315,437),(344,432),(320,437),(360,430)),
]
# Source chin defines the anatomical normalization, distinct from crop height.
hpx=442-54
def from_pair(f,s):
    return np.array([(f[0]-(W-1)/2)*S,(s[0]-(W-1)/2)*S,.04-(((f[1]+s[1])/2)-36)*S])
A=[];B=[]
for name,fs,ss,fp,sp in rows:
    a=from_pair(fp,sp);b=from_pair(fs,ss);A.append(a);B.append(b)
    if name.endswith("_R") or name=="nape":
        a=a.copy();b=b.copy();a[0]*=-1;b[0]*=-1;A.append(a);B.append(b)
# Stabilize posterior skull, neck base, and temple; keep changes bounded.
for x,y,z in [(0,.30,-.26),(.22,.15,-.24),(-.22,.15,-.24),(0,.24,-.88),(.18,.12,-.91),(-.18,.12,-.91)]:
    A.append(np.array([x,y,z]));B.append(np.array([x,y,z]))
A=np.asarray(A);B=np.asarray(B)
delta=np.clip(B-A,-.085,.085)
rbf=RBFInterpolator(A,delta,kernel="thin_plate_spline",smoothing=.025)
origin=np.array([C[0],C[1],hi[2]])
def warp(v):
    q=(v-origin)/H;d=rbf(q)
    mag=np.linalg.norm(d,axis=1);d*=np.minimum(1,.085/np.maximum(mag,1e-9))[:,None]
    return v+H*d
# All actual existing independent facial meshes and all shape keys move
# with the same continuous field. Nose/ears/lip outer skin are still integrated.
for ob in parts:
    mat=np.asarray(ob.matrix_world,float);inv=np.linalg.inv(mat)
    def change(seq):
        a=np.empty(len(seq)*3,np.float32);seq.foreach_get("co",a)
        q=a.reshape(-1,3).astype(float)@mat[:3,:3].T+mat[:3,3]
        q=warp(q)@inv[:3,:3].T+inv[:3,3];seq.foreach_set("co",q.astype(np.float32).ravel())
    ks=ob.data.shape_keys
    if ks:
        for k in ks.key_blocks:change(k.data)
        a=np.empty(len(ob.data.vertices)*3,np.float32);ks.key_blocks[0].data.foreach_get("co",a);ob.data.vertices.foreach_set("co",a)
    else:change(ob.data.vertices)
    ob.data.update()
bpy.context.view_layer.update()
# Separate model part bounds in the common anatomical H reference.
Hworld=H*hpx*S
bounds={}
for ob in parts:
    p,_=get(ob)
    if len(p):
        bounds[ob.name]={"width_height_depth_over_H":[float(x) for x in (np.ptp(p,axis=0)[[0,2,1]]/Hworld)],"center_from_crown_over_H":((p.mean(0)-origin)/Hworld).tolist()}
def make_tree(obs):
    vv=[];ff=[]
    for ob in obs:
        p,f=get(ob);k=len(vv);vv.extend(Vector(x) for x in p);ff.extend(tuple(k+i for i in v) for v in f)
    return BVHTree.FromPolygons(vv,ff,all_triangles=False)
tree=make_tree(parts);oldtree=BVHTree.FromPolygons([Vector(x) for x in V],F,all_triangles=False)
angles={"front":0,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4,"back":math.pi}
offsets={"front":-.005713062457804868,"back":.0035317378422675685,"left_profile":-.05010689314634681,"right_profile":.050823147419861006,"left_45":-.010704868528481945,"right_45":.011112211264207916}
def source(n):
    im=Image.open(M/(n+".png")).convert("RGBA");x0,y0,x1,y1=D[n]["bbox"];h=y1-y0
    scale=(W-1)/(1.08*h);crop=im.crop((x0,y0,x1+1,y1+1));crop=crop.resize((max(1,round(crop.width*scale)),max(1,round(crop.height*scale))),Image.Resampling.LANCZOS)
    center=W/2+offsets[n]/1.08*(W-1);xy=(round(center-crop.width/2),round(.04/1.08*(W-1)))
    out=Image.new("RGB",(W,W),(35,35,35));out.paste(crop,xy,crop)
    alpha=Image.new("L",(W,W));alpha.paste(crop.getchannel("A"),xy)
    mask=np.asarray(alpha)>=128;edge=mask&~binary_erosion(mask)
    return out,mask,edge
def render(t,n):
    a=angles[n];r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0]);dv=Vector(-d)
    im=np.zeros((W,W,3),np.uint8)+35;mask=np.zeros((W,W),bool)
    for y in range(W):
        zz=hi[2]+.04*H-y/(W-1)*1.08*H
        for x in range(W):
            p=C+r*((x/(W-1)-.5)*1.08*H)+d*2*H;p[2]=zz
            hit,no,_,_=t.ray_cast(Vector(p),dv,4*H)
            if hit is not None:
                mask[y,x]=True;im[y,x]=np.uint8(np.array([208,174,158])*(.45+.55*abs(no.dot(Vector(d)))))
    return im,mask
panel=Image.new("RGB",(W*3,(W+36)*len(angles)),(30,34,40));dr=ImageDraw.Draw(panel)
scores={}
for j,n in enumerate(angles):
    src,mask,edge=source(n);base=np.asarray(src).copy();base[edge]=[80,240,140]
    y=j*(W+36);panel.paste(Image.fromarray(base),(0,y+36));dr.text((8,y+10),n+" | actual alpha boundary",fill="white")
    vals=[]
    for i,t in enumerate((oldtree,tree),1):
        im,pred=render(t,n);iou=float((mask&pred).sum()/max(1,(mask|pred).sum()));vals.append(iou)
        im[edge]=[80,240,140]
        panel.paste(Image.fromarray(im),(i*W,y+36));dr.text((i*W+8,y+10),("Prior skin" if i==1 else "Assembled head")+" | IoU %.3f"%iou,fill="white")
    scores[n]=vals
panel.save(O/"P507_head_assy.jpg",quality=95)
# Dimensioned source view; manual anchor readings, not automatic detection.
sheet=Image.new("RGB",(1320,640),(30,34,40));draw=ImageDraw.Draw(sheet)
for i,n in enumerate(("front","left_profile")):
    src,_,edge=source(n);a=np.asarray(src).copy();a[edge]=[80,240,140];x=i*650+10
    sheet.paste(Image.fromarray(a),(x,40));draw.text((x,12),n+" | H = crown to chin (388 review px)",fill="white")
    for k,(name,fs,ss,fp,sp) in enumerate(rows):
        u,v=fs if i==0 else ss;v-=36
        px,py=x+u,40+v
        draw.ellipse((px-3,py-3,px+3,py+3),fill=(255,205,65))
        draw.line((px,py,x+485,60+k*45),fill=(180,180,180),width=1)
        draw.text((x+487,50+k*45),name,fill="white")
        draw.text((x+487,63+k*45),"Y/H %.3f"%((v+36-54)/hpx),fill=(255,205,65))
    draw.text((x,534),"Manual landmark readings; source contours from 4K alpha",fill="white")
draw.text((15,574),"Front pupil spacing %.3f H | nose width (approx) %.3f H | mouth width (approx) %.3f H"%(107/hpx,39/hpx,77/hpx),fill="white")
draw.text((15,595),"Profile ear height %.3f H | chin-to-ear vertical distance %.3f H"%(97/hpx,159/hpx),fill="white")
sheet.save(O/"P507_part_dimensions.jpg",quality=95)
# Retain actual fitted head for verification without publishing.
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
bpy.ops.export_scene.gltf(filepath=str(O/"P507_head_assy.glb"),export_format="GLB",use_selection=True,export_animations=False)
(O/"audit.json").write_text(json.dumps({"revision":"P507","landmarks_manual":True,"source_landmarks_review_pixels":rows,"head_height_source_review_px":hpx,"model_part_bounds":bounds,"scores_prior_skin_vs_assy":scores,"nose_ears_outer_lips_integrated":True,"hair_attachment_not_registered":True,"texture_rebake":False,"quality_pass":False},indent=2))
print("P507_COMPLETE",scores,flush=True)
