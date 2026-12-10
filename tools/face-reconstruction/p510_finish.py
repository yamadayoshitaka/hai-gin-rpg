"""P510 fresh stock carving. No prior mesh or Blender file is imported.
Six registered silhouettes cut a common scalar field, surface nets reconstruct
the boundary inside Blender. Top/bottom are uncalibrated review references.
Sockets and mating parts are complementary implicit cuts; depth is estimated.
"""
import math,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
O=Path("work/p510");O.mkdir(parents=True,exist_ok=True)
M=Path("work/p506/measure");I=Path("work/p506/intake/corrected")
D=json.loads((M/"measurements.json").read_text())
manifest=json.loads((I/"candidate_manifest.json").read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
offset={"front":-.005713,"back":.003532,"left_profile":-.050107,"right_profile":.050823,"left_45":-.010705,"right_45":.011112}
# Use normalized full crown-to-neck image height = 1. Anatomical H is .875.
H=.875; views={}
for name,a in angles.items():
    im=Image.open(M/(name+".png")).convert("RGBA")
    x0,y0,x1,y1=D[name]["bbox"];h=y1-y0;mid=(x0+x1)/2
    crop=im.crop((x0,y0,x1+1,y1+1));size=(max(2,round(crop.width*1536/h)),1537)
    pix=np.asarray(crop.resize(size,Image.Resampling.LANCZOS))
    mask=pix[:,:,3]>=128
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/1536
    # Pad with exterior; source neck crop is an intentional base cut.
    sdf=np.pad(sdf,2,constant_values=-.005)
    rgb=pix[:,:,:3].astype(np.float32)/255
    nearest=ndi.distance_transform_edt(~mask,return_distances=False,return_indices=True)
    rgb=rgb[nearest[0],nearest[1]]
    views[name]={"a":a,"rgb":rgb,"mask":mask,"sdf":sdf,"offset":offset[name],"aspect":(x1-x0)/h}
# 0.004 Hcrop grid pitch. Independent stock axes in world coordinates.
step=.004
ax=[np.arange(-.52,.521,step,dtype=np.float32),np.arange(-.58,.581,step,dtype=np.float32),np.arange(-1.016,.025,step,dtype=np.float32)]
X,Y,Z=np.ix_(*ax)
shape=tuple(len(a) for a in ax);print("P510_STOCK",shape,flush=True)
def sample2(name,u,z):
    v=views[name];s=v["sdf"];h,w=v["mask"].shape
    xx=(u-v["offset"])*1536+(w-1)/2+2
    yy=-z*1536+2
    xx,yy=np.broadcast_arrays(xx,yy)
    return ndi.map_coordinates(s,[yy,xx],order=1,mode="constant",cval=-.025,prefilter=False)
# Signed positive inside. Each view extrudes its exact silhouette through stock.
field=np.full(shape,1,np.float32)
for name,a in angles.items():
    u=X*math.cos(a)+Y*math.sin(a)
    # Broadcast projection in slabs of z, limiting temporary memory.
    for k in range(0,shape[2],24):
        sl=slice(k,min(k+24,shape[2]))
        q=sample2(name,u,Z[:,:,sl])
        field[:,:,sl]=np.minimum(field[:,:,sl],q)
    print("P510_CUT",name,int(np.count_nonzero(field>0)),flush=True)
# Mild smoothing at voxel scale, keep cutting masks as a hard outside constraint.
# Reconstruct rounded cross sections rather than retaining six planar cuts.
# Use periodic angular smoothing and much smaller vertical smoothing near chin.
raw=field.copy()
theta=np.linspace(0,2*np.pi,240,endpoint=False)
ct=np.cos(theta);st=np.sin(theta)
rr=np.arange(0,.80,step/2,dtype=np.float32)
xx,yy=np.meshgrid(ax[0],ax[1],indexing="ij")
centers=[];radii=[]
for k in range(shape[2]):
    solid=raw[:,:,k]>0
    if solid.any():
        ij=np.argwhere(solid);center=ij.mean(0)
        cx=float(np.interp(center[0],np.arange(len(ax[0])),ax[0]))
        cy=float(np.interp(center[1],np.arange(len(ax[1])),ax[1]))
        p=np.array([(cx+ct[:,None]*rr-ax[0][0])/step,(cy+st[:,None]*rr-ax[1][0])/step])
        vals=ndi.map_coordinates(raw[:,:,k],p,order=1,mode="constant",cval=-1,prefilter=False)
        inside=vals>0
        last=np.max(np.where(inside,np.arange(len(rr))[None,:],0),axis=1)
        nxt=np.minimum(last+1,len(rr)-1)
        va=vals[np.arange(len(theta)),last];vb=vals[np.arange(len(theta)),nxt]
        rad=rr[last]+(step/2)*np.clip(va/np.maximum(va-vb,1e-7),0,1)
        # Preserve facial protrusions while rounding the posterior cranium.
        sigma=7.5 if ax[2][k]>-.40 else 4.0
        rad=ndi.gaussian_filter1d(rad,sigma,mode="wrap")
        centers.append([cx,cy]);radii.append(rad)
    else:centers.append([np.nan,np.nan]);radii.append(np.zeros_like(theta))
centers=np.asarray(centers);radii=np.asarray(radii)
valid=np.isfinite(centers[:,0])
for j in range(2):centers[:,j]=np.interp(np.arange(len(valid)),np.flatnonzero(valid),centers[valid,j])
centers=ndi.gaussian_filter1d(centers,2.2,axis=0,mode="nearest")
r1=ndi.gaussian_filter1d(radii,2.5,axis=0,mode="nearest")
r2=ndi.gaussian_filter1d(radii,1.1,axis=0,mode="nearest")
blend=np.exp(-((ax[2]+.84)/.09)**2)
radii=r1*(1-blend[:,None])+r2*blend[:,None]
# Finish only the lateral ear seat and jaw/neck, before independent ears
# are made. The full-head silhouettes include ears, so blindly preserving
# every lateral radius would keep the extruded ear ridge in the skin stock.
def window(x,lo,hi,fade):
    return np.clip((x-lo)/fade,0,1)*np.clip((hi-x)/fade,0,1)
zrow=ax[2].astype(float)
side=(np.abs(ct)**2.5)[None,:]
ear_band=window(zrow,-.68,-.40,.075)[:,None]
# Smooth longitudinally across the ear band and its neighboring cheek.
soft=ndi.gaussian_filter1d(radii,8.0,axis=0,mode="nearest")
soft=ndi.gaussian_filter1d(soft,5.5,axis=1,mode="wrap")
ew=.88*ear_band*side
radii=(1-ew)*radii+ew*soft
# Remove the remaining broad ear protrusion by a shape-preserving
# interpolation between the temple and below-ear base, on the lateral seat
# only. The independent ear will restore the full silhouette later.
from scipy.interpolate import PchipInterpolator
knots=np.flatnonzero((zrow<=-.69)|(zrow>=-.39))
seat=PchipInterpolator(zrow[knots],radii[knots],axis=0)(zrow)
seat=np.maximum(seat,0)
wseat=.64*window(zrow,-.66,-.42,.055)[:,None]*side
radii-=wseat*np.clip(radii-seat,0,.065)
# Under-chin and mandibular side transition: more vertical continuity at the
# side and rear of the jaw, less near the frontal profile to preserve chin tip.
jaw=window(zrow,-.96,-.69,.065)[:,None]
front=np.clip(-st,0,1)[None,:]**5
jw=.78*jaw*(1-.82*front)
smooth_jaw=ndi.gaussian_filter1d(radii,6.0,axis=0,mode="nearest")
smooth_jaw=ndi.gaussian_filter1d(smooth_jaw,4.5,axis=1,mode="wrap")
radii=(1-jw)*radii+jw*smooth_jaw
# Reduce the ear-induced movement of each cross-section center.
cw=.65*window(zrow,-.70,-.39,.085)[:,None]
centers=centers*(1-cw)+ndi.gaussian_filter1d(centers,8,axis=0,mode="nearest")*cw
for k in range(shape[2]):
    if not valid[k]:
        field[:,:,k]=np.minimum(raw[:,:,k],-step*.1)
        continue
    x=xx-centers[k,0];y=yy-centers[k,1];ang=(np.arctan2(y,x)%(2*np.pi))*len(theta)/(2*np.pi)
    r=np.interp(ang.ravel(),np.arange(len(theta)+1),np.r_[radii[k],radii[k,0]]).reshape(xx.shape)
    field[:,:,k]=r-np.hypot(x,y)
field=ndi.gaussian_filter(field,1.05)
# Do not clamp back onto the planar silhouette intersection. Compare the
# finished surface to the source and keep the rounded geometry only for review.
del raw,centers,radii,r1,r2
print("P510_ROUNDED_STOCK",int((field>0).sum()),flush=True)
field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
# Surface nets: one vertex per crossing cell, averaged exact edge intersections.
corners=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]],np.int32)
edges=[(i,j) for i in range(8) for j in range(i+1,8) if np.abs(corners[i]-corners[j]).sum()==1]
def net(f):
    sz=np.array(f.shape)-1
    sl=lambda c:tuple(slice(int(v),int(v+n)) for v,n in zip(c,sz))
    mask=np.zeros(tuple(sz),np.uint8)
    for i,c in enumerate(corners):mask|=((f[sl(c)]>0).astype(np.uint8)<<i)
    cells=np.argwhere((mask!=0)&(mask!=255));del mask
    if len(cells)<10:return None,None
    vals=np.stack([f[tuple((cells+c).T)] for c in corners],axis=1)
    p=np.zeros((len(cells),3),np.float32);cnt=np.zeros(len(cells),np.float32)
    for i,j in edges:
        a,b=vals[:,i],vals[:,j];ok=(a>0)!=(b>0)
        t=a[ok]/(a[ok]-b[ok]);p[ok]+=corners[i]+t[:,None]*(corners[j]-corners[i]);cnt[ok]+=1
    p=p/np.maximum(cnt[:,None],1)+cells
    p=p*step+np.array([a[0] for a in ax])
    ids=np.full(tuple(sz),-1,np.int32);ids[tuple(cells.T)]=np.arange(len(cells),dtype=np.int32)
    faces=[]
    for k in range(3):
        m=np.moveaxis(f,k,0);cross=(m[:-1,1:-1,1:-1]>0)!=(m[1:,1:-1,1:-1]>0)
        idx=np.argwhere(cross);idx[:,1:]+=1
        # Four incident cells around each crossing grid edge.
        i0=idx.copy();i0[:,1:]-=1
        i1=i0.copy();i1[:,1]+=1
        i2=i1.copy();i2[:,2]+=1
        i3=i0.copy();i3[:,2]+=1
        lut=np.moveaxis(ids,k,0)
        q=np.stack([lut[tuple(i.T)] for i in (i0,i1,i2,i3)],axis=1)
        valid=(q>=0).all(axis=1)
        q=q[valid];sgn=m[tuple(idx[valid].T)]>0
        # cyclic axis permutation reverses handedness for Y.
        flip=sgn if k==1 else ~sgn
        q[flip]=q[flip][:,::-1]
        faces.append(q)
    return p,np.concatenate(faces)
# Sample the first visible surface from front/back for a given landmark.
def front_surface(x,z):
    i=int(np.argmin(abs(ax[0]-x)));k=int(np.argmin(abs(ax[2]-z)))
    j=np.flatnonzero(field[i,:,k]>0)
    return float(ax[1][j[0]]) if len(j) else -.22
# Dimensioned anatomical controls from P507 source review, not physical mm.
eye_x=.121;eye_z=-.460;nose_z=-.590;lip_z=-.736
part_refs={}
for name in ("eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right"):
    key="bald/"+name;im=Image.open(I/manifest["slots"][key]["path"]).convert("RGBA")
    a=np.asarray(im);ys,xs=np.where(a[:,:,3]>=128)
    part_refs[name]={"native_size":list(im.size),"alpha_bbox":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],"aspect":float((xs.max()-xs.min()+1)/(ys.max()-ys.min()+1))}
def ell(cx,cy,cz,rx,ry,rz):
    return ((1-np.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2+((Z-cz)/rz)**2))*min(rx,ry,rz)).astype(np.float32)
mat=bpy.data.materials.new("P510_source_projected_skin");mat.use_nodes=True
nodes=mat.node_tree.nodes;node=nodes.new("ShaderNodeVertexColor");node.layer_name="SourceColor"
bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.56
mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
def rgb_for(p,norm):
    result=np.zeros((len(p),3),np.float32);total=np.zeros(len(p),np.float32)
    for n,v in views.items():
        a=v["a"];r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0])
        u=p@r;z=p[:,2];h,w=v["rgb"].shape[:2]
        xx=(u-v["offset"])*1536+(w-1)/2;yy=-z*1536
        rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,j],[yy,xx],order=1,mode="nearest",prefilter=False) for j in range(3)],axis=1)
        # Use smooth azimuth weights independent of voxel normal jitter.
        # The original P508 used abrupt face-region switches.
        rad=np.column_stack((p[:,0],p[:,1],np.zeros(len(p))))
        rad/=np.maximum(np.linalg.norm(rad,axis=1)[:,None],.025)
        weight=np.maximum(rad@d,0)**4+.002
        front_zone=np.clip((-p[:,1]-.06)/.12,0,1)
        front_zone=front_zone*front_zone*(3-2*front_zone)
        if n=="front":weight+=front_zone*.45
        elif n!="back":weight*=1-.65*front_zone
        result+=rgb*weight[:,None];total+=weight
    result=np.where(total[:,None]>1e-8,result/np.maximum(total[:,None],1e-8),np.array([.76,.62,.57]))
    # Source photographs contain lighting and ear features. Do not carry the
    # photographed ear into a smooth seat, or bake the dark underside into
    # the material. This is local color correction, not recovered true albedo.
    rad=np.column_stack((p[:,0],p[:,1],np.zeros(len(p))))
    rad/=np.maximum(np.linalg.norm(rad,axis=1)[:,None],.025)
    lateral=np.abs(rad[:,0])**3
    ear=window(p[:,2],-.70,-.37,.080)*lateral
    under=window(p[:,2],-.96,-.72,.055)*np.clip((-norm[:,2]-.12)/.58,0,1)
    # Skin samples are taken from the actual back/side reference forehead.
    skin_samples=[]
    for key in ("back","left_profile","right_profile"):
        v=views[key];h,w=v["mask"].shape
        crop=v["rgb"][int(.20*h):int(.34*h),int(.43*w):int(.57*w)]
        skin_samples.append(np.median(crop.reshape(-1,3),axis=0))
    neutral=np.median(np.array(skin_samples),axis=0)
    # Retain source skin color variation, remove strong dark bands and ghost ears.
    lum=result@np.array([.2126,.7152,.0722])
    nl=float(neutral@np.array([.2126,.7152,.0722]))
    dark=np.clip((nl*.87-lum)/max(nl*.38,.01),0,1)
    mix=np.clip(.82*ear+.92*under*dark,0,.96)
    result=result*(1-mix[:,None])+neutral*mix[:,None]
    return np.where(result<=.04045,result/12.92,((result+.055)/1.055)**2.4)
def obj_from_field(name,f,paint=True):
    p,faces=net(f)
    if p is None:raise RuntimeError("Empty cut: "+name)
    me=bpy.data.meshes.new(name);me.from_pydata(p.tolist(),[],faces.tolist());me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for face in me.polygons:face.use_smooth=True
    if paint:
        pp=np.array([tuple(v.co) for v in me.vertices]);no=np.array([tuple(v.normal) for v in me.vertices])
        c=rgb_for(pp,no);col=me.color_attributes.new(name="SourceColor",type="FLOAT_COLOR",domain="POINT")
        col.data.foreach_set("color",np.column_stack((c,np.ones(len(c)))).astype(np.float32).ravel())
    print("P510_MESH",name,len(me.vertices),len(me.polygons),flush=True)
    return ob
# STAGE 1: Head stock only. No cavity cuts, no separate face parts.
# Their assembly is explicitly deferred until the 360 review is accepted.
stock=obj_from_field("P510_finished_head_stock",field,True)
del field
bpy.context.view_layer.update()
me=stock.data
vs=[v.co.copy() for v in me.vertices];fs=[tuple(p.vertices) for p in me.polygons]
tree=BVHTree.FromPolygons(vs,fs,all_triangles=False)
cs=np.asarray([tuple(v.color[:3]) for v in me.color_attributes["SourceColor"].data])
import bmesh
bm=bmesh.new();bm.from_mesh(me)
topology={"nonmanifold_edges":sum(not e.is_manifold for e in bm.edges),"vertices":len(me.vertices),"faces":len(me.polygons)}
bm.free()
def camera(az,el=0):
    a,e=np.radians([az,el])
    d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
    r=np.array([np.cos(a),np.sin(a),0.])
    u=np.cross(d,r)
    return r,u,d
def render(az,el=0,W=112,paint=False,metrics=True):
    r,u,d=camera(az,el);center=np.array([0.,0.,-.50])
    grid=np.linspace(-.55,.55,W)
    im=np.zeros((W,W,3),np.uint8)+35;mask=np.zeros((W,W),bool)
    normals=np.zeros((W,W,3),np.float32)
    dv=Vector(-d);light=Vector((-.32,-.6,.72)).normalized()
    for iy,yy in enumerate(grid[::-1]):
        for ix,xx in enumerate(grid):
            start=center+r*xx+u*yy+d*2
            q,no,face,dist=tree.ray_cast(Vector(start),dv,4)
            if q is None:continue
            mask[iy,ix]=True;normals[iy,ix]=no
            if paint:
                c=cs[np.asarray(fs[face])].mean(0)
            else:c=np.array([.53,.47,.40])
            c=np.clip(c*(.40+.60*max(0,no.dot(light))),0,1)
            im[iy,ix]=np.uint8(np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)*255)
    report={}
    if metrics:
        dots=[]
        for axis in (0,1):
            m=np.moveaxis(mask,axis,0);n=np.moveaxis(normals,axis,0)
            ok=m[1:]&m[:-1]
            v=np.sum(n[1:]*n[:-1],axis=2)[ok]
            if len(v):dots.append(v)
        angles_deg=np.degrees(np.arccos(np.clip(np.concatenate(dots),-1,1))) if dots else np.array([180.])
        report={"coverage":float(mask.mean()),"adjacent_normal_angle_p95_deg":float(np.percentile(angles_deg,95)),"normal_angle_over_35_fraction":float(np.mean(angles_deg>35))}
    return Image.fromarray(im),mask,report
# Six reference checks use the original registered geometry. The 720 other
# angle checks are geometric diagnostics, not fake source agreement.
scores={}
W=384;panel=Image.new("RGB",(W*3,(W+30)*len(angles)),(28,33,39));dr=ImageDraw.Draw(panel)
for j,(n,a) in enumerate(angles.items()):
    v=views[n];h,w=v["mask"].shape
    # Match the centered projection in render.
    u=np.linspace(-.55,.55,W);z=np.linspace(.05,-1.05,W)
    xx,yy=np.meshgrid((u-v["offset"])*1536+(w-1)/2,-z*1536)
    ref=ndi.map_coordinates(v["mask"].astype(np.uint8),[yy,xx],order=0,mode="constant",cval=0).astype(bool)
    rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    source=np.where(ref[:,:,None],rgb*255,35).astype(np.uint8)
    edge=ref&~ndi.binary_erosion(ref);source[edge]=[80,240,140]
    clay,pred,_=render(math.degrees(a),W=W,paint=False,metrics=False)
    painted,_,_=render(math.degrees(a),W=W,paint=True,metrics=False)
    score=float((pred&ref).sum()/max(1,(pred|ref).sum()))
    scores[n]=score
    y=j*(W+30)
    for i,(im,label) in enumerate([(Image.fromarray(source),n+" | source"),(clay,"clay | IoU %.2f%%"%(score*100)),(painted,"color projection")]):
        arr=np.array(im);arr[edge]=[80,240,140]
        panel.paste(Image.fromarray(arr),(i*W,y+30));dr.text((i*W+6,y+8),label,fill="white")
panel.save(O/"P510_head_comparison.jpg",quality=95)
# Extra inspection of ear seat and jaw underside, colored and clay.
T=360;close=Image.new("RGB",(T*2,(T+22)*6),(28,33,39));dd=ImageDraw.Draw(close)
for j,(az,el) in enumerate([(90,0),(-90,0),(45,-25),(-45,-25),(90,25),(-90,25)]):
    for k,paint in enumerate((False,True)):
        im,_,_=render(az,el,W=T,paint=paint,metrics=False)
        close.paste(im,(k*T,j*(T+22)+22))
        dd.text((k*T+5,j*(T+22)+3),str(az)+" / "+str(el)+" | "+("source color" if paint else "clay"),fill="white")
close.save(O/"P510_ear_jaw_review.jpg",quality=95)
# One-degree full circles, one horizontal and one vertical. Save all
# 720 actual low-res clay renders as two contact sheets, and a separate
# higher resolution overview every 15 degrees.
results={}
for axis in ("horizontal","vertical"):
    tile=84;cols=20;rows=18
    sheet=Image.new("RGB",(cols*tile,rows*(tile+14)),(28,33,39));draw=ImageDraw.Draw(sheet)
    big=208;review=Image.new("RGB",(6*big,4*(big+20)),(28,33,39));d2=ImageDraw.Draw(review)
    rec=[]
    for degree in range(360):
        az,el=(degree,0) if axis=="horizontal" else (0,degree)
        im,_,m=render(az,el,W=tile,paint=False);m["degree"]=degree;rec.append(m)
        x=degree%cols*tile;y=degree//cols*(tile+14);sheet.paste(im,(x,y+14));draw.text((x+3,y+1),str(degree),fill="white")
        if degree%15==0:
            im,_,_=render(az,el,W=big,paint=False,metrics=False);k=degree//15;x=k%6*big;y=k//6*(big+20)
            review.paste(im,(x,y+20));d2.text((x+5,y+4),axis+" "+str(degree)+" deg",fill="white")
        if degree%60==0:print("P510_360",axis,degree,flush=True)
    sheet.save(O/("P510_"+axis+"_360_all.jpg"),quality=92)
    review.save(O/("P510_"+axis+"_360_review.jpg"),quality=95)
    results[axis]=rec
# Save only finished stock. Parts are deliberately not created or attached.
bpy.ops.object.select_all(action="DESELECT");stock.select_set(True)
bpy.context.view_layer.objects.active=stock
bpy.ops.export_scene.gltf(filepath=str(O/"P510_head_stock.glb"),export_format="GLB",use_selection=True,export_animations=False)
audit={"revision":"P510","stage":"head stock finish before sockets or parts","no_prior_mesh":True,"source_views":list(angles),"source_iou":scores,"topology":topology,"inspection_angles":results,"inspection_resolution_px":84,"source_comparison_px":384,"part_refs":part_refs,"parts_attached":False,"part_stage_deferred":True,"ear_seat_provisional":True,"ear_removed_from_stock_intentionally":True,"jaw_local_smoothing":True,"local_color_correction":True,"top_bottom_uncalibrated":True,"quality_pass":False,"releaseApproved":False}
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P510_BODY_COMPLETE",scores,topology,flush=True)
