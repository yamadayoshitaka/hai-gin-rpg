"""P518 single-volume hair reconstruction; no previous hair mesh or separately
generated ribbon. Exact P516 GLB is immutable. Registered cameras are estimates.
Hair-only alpha openings are visibility constraints, not through-cut masks."""
import json,math,gc,os
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
import cv2
cv2.setNumThreads(2)
O=Path("work/p518");O.mkdir(parents=True,exist_ok=True)
I=O/"intake"
manifest=json.loads((I/"candidate_manifest.json").read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
path=next(Path("work/p518-head").rglob(os.environ.get("HEAD_GLB_NAME","P516_head_assy.glb")))
bpy.ops.import_scene.gltf(filepath=str(path))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert len(head)>=8
def mesh_arrays(obs):
    pp=[];ff=[];k=0
    for o in obs:
        v=np.array([tuple(o.matrix_world@x.co) for x in o.data.vertices],np.float32)
        pp.append(v);ff.extend(tuple(k+i for i in f.vertices) for f in o.data.polygons);k+=len(v)
    return np.concatenate(pp),ff
hp,hf=mesh_arrays(head)
ht=BVHTree.FromPolygons([Vector(v) for v in hp],hf,all_triangles=False)
skin=[o for o in head if not any(k in o.name.lower() for k in ("ear_","eyeball","oral"))]
assert skin
sp,sf=mesh_arrays(skin);st=BVHTree.FromPolygons([Vector(v) for v in sp],sf,all_triangles=False)
lo,hi=hp.min(0),hp.max(0);H=float(hi[2]-lo[2])
assert .8<H<1.2,(lo,hi)
print("P518_P516_BOUNDS",lo,hi,flush=True)
expected=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
names=[n for n in expected if "hair/"+n in manifest["slots"]]
assert len(names)>=8 and "front" in names
V={};raws={};measure={}
def read(key):
    r=manifest["slots"][key];im=Image.open(I/r["path"]).convert("RGBA")
    a=np.asarray(im);return a,r
# Independent source images share a 519px tall hair-only reference canvas.
# Establish one isotropic scale from front crown width relative to approved
# head, then keep the same scale in other cameras; do not stretch each view.
a,_=read("hair/front");m=a[:,:,3]>=128;ys,xs=np.where(m)
y0,y1=ys.min(),ys.max();w0=a.shape[1]
upper=m.copy();upper[int(y0+.48*(y1-y0)):]=False
_,ux=np.where(upper)
crown=sp[(sp[:,2]>hi[2]-.40*H)&(sp[:,2]<hi[2]-.12*H)]
assert len(crown)>100
crownw=float(np.ptp(crown[:,0]))
# Clearance allowance estimates initial camera registration, not geometry.
native_scale=(crownw+.045*H)/max(1,np.ptp(ux))
common_scale=native_scale*a.shape[0]
crown_z=float(hi[2]+.035*H)
for n in names:
    k=expected.index(n)
    a,r0=read("hair/"+n);hh,ww=a.shape[:2]
    sc=4096/max(hh,ww);wh=(round(ww*sc),round(hh*sc))
    alpha=cv2.resize(a[:,:,3],wh,interpolation=cv2.INTER_LINEAR);mask=alpha>=128
    # Keep every contour and interior gap. Remove only isolated one-native-
    # pixel specks without any surviving main component contact.
    lab,num=ndi.label(mask);counts=np.bincount(lab.ravel())
    keep=counts>=max(8,int(sc*sc*.6));keep[0]=False;mask=keep[lab]
    del lab
    yy,xx=np.where(mask);assert len(xx)>100,n
    # Record every row's foreground runs, not only its left/right extremes.
    runs=[];outer=np.zeros_like(mask)
    for y in range(mask.shape[0]):
        changes=np.flatnonzero(np.diff(np.r_[False,mask[y],False].astype(np.int8)))
        runs.append(changes.tolist())
        if len(changes):outer[y,changes[0]:changes[-1]]=True
    contours,hier=cv2.findContours(mask.astype(np.uint8),cv2.RETR_TREE,cv2.CHAIN_APPROX_NONE)
    loops=[{"parent":int(hier[0,j,3]),"xy":c.reshape(-1,2).tolist()} for j,c in enumerate(contours) if len(c)>5]
    # Save exact 4K derived masks and every row dimension, retain holes.
    dst=O/"measure";dst.mkdir(exist_ok=True)
    Image.fromarray(mask.astype(np.uint8)*255).save(dst/(n+"_4k_mask.png"))
    (dst/(n+"_contours.json")).write_text(json.dumps({"size":wh,"row_runs":runs,"loops":loops},separators=(",",":")))
    # Use the full common source frame, including relative accessory extent.
    scale=common_scale/hh/sc
    cx=(ww*sc-1)/2;cy=float(yy.min())
    if k<8:
        ang=-k*np.pi/4
        d=np.array([np.sin(ang),-np.cos(ang),0.]);r=np.array([np.cos(ang),np.sin(ang),0.]);u=np.array([0.,0.,1.])
        # Align the crown center, not the bun/ribbon bbox center.
        cr=crown@r
        upper2=mask.copy();upper2[int(yy.min()+.38*np.ptp(yy)):]=False
        _,xx2=np.where(upper2)
        cx=float((np.percentile(xx2,1)+np.percentile(xx2,99))/2)
        rc=float((cr.min()+cr.max())*.5);uc=crown_z
    else:
        d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
        cx=float((xx.min()+xx.max())/2);cy=float((yy.min()+yy.max())/2)
        rc=float((lo[0]+hi[0])*.5);uc=float((lo[1]+hi[1])*.5)*u[1]
    # For bounded memory, distance transform the 4K mask and store float32.
    # Native photo detail is not invented by interpolation.
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)*scale
    out_sdf=(ndi.distance_transform_edt(outer)-ndi.distance_transform_edt(~outer)).astype(np.float32)*scale
    # Store only the bbox with margin and adjust projection pixel origin.
    x0=max(0,int(xx.min())-100);x1=min(wh[0],int(xx.max())+101)
    y0=max(0,int(yy.min())-100);y1=min(wh[1],int(yy.max())+101)
    rgb=cv2.resize(a[:,:,:3],wh,interpolation=cv2.INTER_CUBIC)[y0:y1,x0:x1].copy()
    mk=mask[y0:y1,x0:x1].copy();oo=outer[y0:y1,x0:x1].copy()
    # Nearest actual foreground color prevents background contamination.
    near=ndi.distance_transform_edt(~mk,return_distances=False,return_indices=True)
    rgb=rgb[near[0],near[1]];del near
    V[n]={"d":d,"r":r,"u":u,"scale":scale,"cx":cx-x0,"cy":cy-y0,"rc":rc,"uc":uc,
          "mask":mk,"outer":oo,"sdf":sdf[y0:y1,x0:x1].copy(),"outer_sdf":out_sdf[y0:y1,x0:x1].copy(),"rgb":rgb}
    measure[n]={"native_size":[ww,hh],"working_size":wh,"row_count":wh[1],"contour_loops":len(loops),"contour_points":sum(len(q["xy"]) for q in loops),"scale":scale,"cx":cx,"cy":cy,"rc":rc,"uc":uc,"registration_estimated":True}
    print("P518_MEASURE",n,measure[n],flush=True)
    del sdf,out_sdf,alpha,mask,outer,rgb,runs,loops;gc.collect()
(O/"P518_measurements.json").write_text(json.dumps(measure,indent=2))
# Save source/contour inspection before lengthy 3D work.
sheet=Image.new("RGB",(5*280,4*306),(28,33,39));dr=ImageDraw.Draw(sheet)
for k,n in enumerate(names):
    v=V[n];im=Image.fromarray(np.where(v["mask"][:,:,None],v["rgb"],35).astype(np.uint8))
    im.thumbnail((270,276));x=k%5*280;y=(k//5)*612
    dr.text((x+5,y+5),n+" source",fill="white");sheet.paste(im,(x+(280-im.width)//2,y+25))
    mask=Image.fromarray(v["mask"].astype(np.uint8)*255);mask.thumbnail((270,276))
    dr.text((x+5,y+311),"4K measured mask",fill="white");sheet.paste(mask.convert("RGB"),(x+(280-mask.width)//2,y+331))
sheet.save(O/"P518_source_contours.jpg",quality=92)
# Avoid repeated BLAS allocations in fine-grid slabs.
def dot3(p,v):
    return p[:,0]*v[0]+p[:,1]*v[1]+p[:,2]*v[2]
def project(v,p):
    return np.column_stack(((dot3(p,v["r"])-v["rc"])/v["scale"]+v["cx"],v["cy"]+(v["uc"]-dot3(p,v["u"]))/v["scale"]))
def sample(v,key,p):
    uv=project(v,p)
    return ndi.map_coordinates(v[key],[uv[:,1],uv[:,0]],order=1,mode="constant",cval=-.12,prefilter=False)
# Head frontmost depth maps in each view, built from actual P516 geometry.
# Empty hair-only pixels lying BEHIND the head do not cut rear hair.
DS=560;dlo=-1.15;dhi=1.15;ds=(dhi-dlo)/(DS-1)
dgrid=np.linspace(dlo,dhi,DS)
for n,v in V.items():
    depth=np.full((DS,DS),-2,np.float32)
    d,r,u=v["d"],v["r"],v["u"]
    for j,b in enumerate(dgrid):
        for i,c in enumerate(dgrid):
            q,no,idx,dist=ht.ray_cast(Vector(r*c+u*b+d*2),Vector(-d),4)
            if q is not None:depth[j,i]=np.dot(q,d)
    v["depth"]=depth
    print("P518_HEAD_DEPTH",n,flush=True)
def depths(v,p):
    return ndi.map_coordinates(v["depth"],[(dot3(p,v["u"])-dlo)/ds,(dot3(p,v["r"])-dlo)/ds],order=0,mode="constant",cval=-2,prefilter=False)
# Choose the common rectangular workpiece. Fine pitch is half the P516
# 0.004 spacing; all masks were measured at 4K.
step=.002
ax=[np.arange(-.43,.431,step,dtype=np.float32),np.arange(-.55,.551,step,dtype=np.float32),np.arange(-1.075,.105,step,dtype=np.float32)]
# CPU/RAM budget: slice and mesh in blocks; no 10-view full 3D volumes.
def carve_axes(axes,tol,relax,block=4):
    shape=tuple(len(a) for a in axes);field=np.empty(shape,np.float32)
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    for k in range(0,shape[2],block):
        zz=axes[2][k:k+block];sh=xx.shape+(len(zz),)
        p=np.column_stack((np.broadcast_to(xx[:,:,None],sh).ravel(),np.broadcast_to(yy[:,:,None],sh).ravel(),np.broadcast_to(zz,sh).ravel()))
        first=np.full(len(p),1.,np.float32);second=first.copy();third=first.copy()
        # Outer contour is common stock; inconsistent camera projections
        # get a bounded allowance, not unlimited majority-vote expansion.
        for n,v in V.items():
            q=sample(v,"outer_sdf",p).astype(np.float32)
            if n in ("top","bottom"):q+=.015
            third=np.minimum(third,np.maximum(second,q))
            second=np.minimum(second,np.maximum(first,q));first=np.minimum(first,q)
        outer=np.minimum(second+tol,first+relax)
        # Visible internal cuts: use exact mask only in front of actual head.
        # A hole in a front picture cannot remove the hair behind the head.
        for n,v in V.items():
            if n=="bottom":continue # bottom cavity handled by head subtraction
            hit=depths(v,p);front=(dot3(p,v["d"])>=hit-.003)
            q=sample(v,"sdf",p).astype(np.float32)
            # Only cut from the direction facing the voxel's radial position.
            direction=dot3(p,v["d"])
            radial=direction-(np.array([0.,(lo[1]+hi[1])*.5,-.32])@v["d"])
            w=front&(radial>-.015)
            outer=np.minimum(outer,np.where(w,q+relax,1.))
        field[:,:,k:k+len(zz)]=outer.reshape(sh)
        if k%64==0:print("P518_CARVE",shape,k,flush=True)
    return field
# The head cavity is obtained by ray cutting actual P516 triangles. Core
# skin and detached ears are cut separately to avoid bridging their gaps.
def cavity_axes(axes):
    nx,ny,nz=map(len,axes);occ=np.zeros((nx,ny,nz),np.bool_)
    trees=[st]
    for o in head:
        if "ear_" in o.name.lower():
            vp,fp=mesh_arrays([o]);trees.append(BVHTree.FromPolygons([Vector(v) for v in vp],fp,all_triangles=False))
    for j,y in enumerate(axes[1]):
        for k,z in enumerate(axes[2]):
            for tr in trees:
                l,_,_,_=tr.ray_cast(Vector((-2.,float(y),float(z))),Vector((1.,0.,0.)),4.)
                if l is None:continue
                r,_,_,_=tr.ray_cast(Vector((2.,float(y),float(z))),Vector((-1.,0.,0.)),4.)
                if r is None or r.x<l.x:continue
                i0=np.searchsorted(axes[0],l.x-.001,side="left");i1=np.searchsorted(axes[0],r.x+.001,side="right")
                occ[i0:i1,j,k]=True
        if j%100==0:print("P518_CAVITY",j,ny,flush=True)
    return occ
# Coarse regression of tolerance against the projected visible mask.
# Projection uses occupied voxel points in front of the head; all ten
# sources receive scores, while top/bottom are separately reported.
ca=[a[::5] for a in ax];cav=cavity_axes(ca)
def point_score(field,axes,cavity):
    ii=np.argwhere((field>0)&~cavity)
    if len(ii)<100:return 0.,{}
    pp=np.column_stack([axes[j][ii[:,j]] for j in range(3)])
    out={}
    for n,v in V.items():
        uv=project(v,pp);vis=(dot3(pp,v["d"])>=depths(v,pp)-.005)
        uv=uv[vis];mk=v["mask"];factor=256/max(mk.shape)
        sz=(max(1,round(mk.shape[1]*factor)),max(1,round(mk.shape[0]*factor)))
        pred=np.zeros((sz[1],sz[0]),np.uint8);xy=np.rint(uv*factor).astype(int)
        good=(xy[:,0]>=0)&(xy[:,0]<sz[0])&(xy[:,1]>=0)&(xy[:,1]<sz[1])
        pred[xy[good,1],xy[good,0]]=1
        rad=max(1,int(round(.010/v["scale"]*factor/2)))
        pred=ndi.binary_dilation(pred,iterations=rad)
        ref=cv2.resize(mk.astype(np.uint8),sz,interpolation=cv2.INTER_NEAREST)>0
        out[n]=float((pred&ref).sum()/max(1,(pred|ref).sum()))
    return float(np.mean(list(out.values()))),out
trials=[]
for tol,relax in [(0.,.012),(.004,.022),(.009,.034),(.014,.048)]:
    f=carve_axes(ca,tol,relax,12);q,sc=point_score(f,ca,cav);trials.append({"tol":tol,"relax":relax,"mean":q,"views":sc});del f
    print("P518_REGRESSION",trials[-1],flush=True)
best=max(trials,key=lambda x:x["mean"]);del cav;gc.collect()
field=carve_axes(ax,best["tol"],best["relax"])
occ=cavity_axes(ax)
# Smooth outer tool marks before subtracting head; preserve thin details.
field=ndi.gaussian_filter(field,.65)
# Cut inner cavity in slabs to avoid a full double-precision 3D distance map.
for k in range(0,len(ax[2]),12):
    sl=slice(k,min(k+12,len(ax[2])))
    # binary interior cut with sub-voxel boundary distance approximation
    field[:,:,sl]=np.minimum(field[:,:,sl],np.where(occ[:,:,sl],-step*.6,step*2))
field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
# Remove only sub-resolution floating voxel clusters, retain all ribbons,
# free locks, and connected components with measurable projected support.
lab,n=ndi.label(field>0);counts=np.bincount(lab.ravel())
keep=counts>=12;keep[0]=False
field[~keep[lab]]=np.minimum(field[~keep[lab]],-step*.2)
components=int(keep.sum());del lab;gc.collect()
print("P518_VOLUMES",components,int((field>0).sum()),flush=True)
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


p,f=net(field);assert p is not None and len(f)>200
# Audit collision against cavity occupancy (excluding cut boundary tolerance).
i=np.clip(np.rint((p-np.array([a[0] for a in ax]))/step).astype(int),0,np.array(field.shape)-1)
inside=occ[tuple(i.T)]
# Signed distance on approved geometry sampled at every 20th vertex.
pen=[]
for q in p[::20]:
    hit,no,ix,d=ht.find_nearest(Vector(q))
    if hit is not None:pen.append(float((Vector(q)-hit).dot(no)))
pen=np.asarray(pen);deep=float(np.mean(pen<-2*step)) if len(pen) else 1.
del field,occ;gc.collect()
me=bpy.data.meshes.new("P518_single_carved_hair");me.from_pydata(p.tolist(),[],f.tolist());me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
ob=bpy.data.objects.new("P518_hair_ribbon_integrated",me);bpy.context.collection.objects.link(ob)
p=np.array([tuple(x.co) for x in me.vertices],np.float32);f=np.array([tuple(x.vertices) for x in me.polygons],np.int32)
norm=np.array([tuple(x.normal) for x in me.polygons],np.float32);cent=p[f].mean(1)
# Project texture from the best-facing source with foreground support.
# Blue ribbon remains part of the same volume, colored by source evidence.
# 4K texture atlas, 10 independent tiles; no background pixels.
tile=1024;atlas=np.zeros((3072,4096,3),np.uint8);maps={}
for j,n in enumerate(names):
    v=V[n];rgb=v["rgb"];h,w=rgb.shape[:2];sc=min((tile-8)/w,(tile-8)/h)
    nw,nh=max(1,round(w*sc)),max(1,round(h*sc))
    ox=j%4*tile+4;oy=j//4*tile+4
    atlas[oy:oy+nh,ox:ox+nw]=cv2.resize(rgb,(nw,nh),interpolation=cv2.INTER_AREA)
    # Edge pad so filtered UV seams do not pull black texels.
    atlas[oy-3:oy,ox:ox+nw]=atlas[oy:oy+1,ox:ox+nw]
    atlas[oy+nh:oy+nh+3,ox:ox+nw]=atlas[oy+nh-1:oy+nh,ox:ox+nw]
    atlas[oy-3:oy+nh+3,ox-3:ox]=atlas[oy-3:oy+nh+3,ox:ox+1]
    atlas[oy-3:oy+nh+3,ox+nw:ox+nw+3]=atlas[oy-3:oy+nh+3,ox+nw-1:ox+nw]
    maps[n]=(ox,oy,nw,nh,w,h)
Image.fromarray(atlas).save(O/"P518_hair_atlas.png")
mat=bpy.data.materials.new("P518_Hair_source_UV");mat.use_nodes=True;node=mat.node_tree.nodes.new("ShaderNodeTexImage")
node.image=bpy.data.images.load(str((O/"P518_hair_atlas.png").resolve()));node.image.pack()
bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.48;mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
me.materials.append(mat);uv=me.uv_layers.new(name="UVMap")
score=np.full((len(f),len(names)),-10,np.float32)
for j,n in enumerate(names):
    v=V[n];support=sample(v,"sdf",cent)
    score[:,j]=norm@v["d"]+np.clip(support/.015,-3,0)
choice=np.argmax(score,axis=1)
loop_uv=np.empty((len(me.loops),2),np.float32)
face_rgb=np.zeros((len(f),3),np.float32)
for j,n in enumerate(names):
    ix=np.flatnonzero(choice==j)
    if not len(ix):continue
    v=V[n];ox,oy,nw,nh,w,h=maps[n];uv0=project(v,p[f[ix].ravel()])
    x=ox+np.clip(uv0[:,0]/max(w-1,1),0,1)*(nw-1);y=oy+np.clip(uv0[:,1]/max(h-1,1),0,1)*(nh-1)
    loop_uv[(ix[:,None]*4+np.arange(4)).ravel()]=np.column_stack(((x+.5)/4096,1-(y+.5)/3072))
    co=atlas[np.rint(y).astype(int),np.rint(x).astype(int)].reshape(-1,4,3).mean(1)
    face_rgb[ix]=co
uv.data.foreach_set("uv",loop_uv.ravel())
for q in me.polygons:q.use_smooth=True
me.update();bpy.context.view_layer.update()
def export(obs,name):
    bpy.ops.object.select_all(action="DESELECT")
    for q in obs:q.select_set(True)
    bpy.context.view_layer.objects.active=obs[-1]
    bpy.ops.export_scene.gltf(filepath=str(O/name),export_format="GLB",use_selection=True,export_animations=False)
export([ob],"P518_hair_only.glb");export(head+[ob],"P518_head_hair_assy.glb")
# Actual Blender BVH geometry inspection. Hair-only and assembled views use
# the identical camera. Source alpha is compared to visible assembled hair.
tree=BVHTree.FromPolygons([Vector(q) for q in p],f.tolist(),all_triangles=False)
def render(v,W=320):
    # Fixed physical frame for each reference; preserve source scale.
    h,w=v["mask"].shape;factor=W/max(h,w)
    rw,rh=max(1,round(w*factor)),max(1,round(h*factor))
    src=Image.fromarray(np.where(v["mask"][:,:,None],v["rgb"],35).astype(np.uint8)).resize((rw,rh),Image.Resampling.LANCZOS)
    hair=np.zeros((rh,rw,3),np.uint8)+35;assy=hair.copy();visible=np.zeros((rh,rw),bool);alone=visible.copy()
    d,r,u=v["d"],v["r"],v["u"];dv=Vector(-d)
    for y in range(rh):
        vv=v["uc"]-(y/factor-v["cy"])*v["scale"]
        for x in range(rw):
            uu=v["rc"]+(x/factor-v["cx"])*v["scale"];origin=Vector(r*uu+u*vv+d*2)
            q,no,idx,dist=tree.ray_cast(origin,dv,4)
            hq,hn,hi,hd=ht.ray_cast(origin,dv,4)
            if q is not None:
                alone[y,x]=True
                co=np.clip(face_rgb[idx]*(.72+.28*abs(no.dot(dv))),0,255).astype(np.uint8);hair[y,x]=co
                if hq is None or dist<hd:assy[y,x]=co;visible[y,x]=True
                else:assy[y,x]=np.array([205,172,157])*(.65+.35*abs(hn.dot(dv)))
            elif hq is not None:assy[y,x]=np.array([205,172,157])*(.65+.35*abs(hn.dot(dv)))
    ref=cv2.resize(v["mask"].astype(np.uint8),(rw,rh),interpolation=cv2.INTER_NEAREST)>0
    score=float((visible&ref).sum()/max(1,(visible|ref).sum()))
    delta=np.zeros((rh,rw,3),np.uint8)+35;delta[visible&ref]=[95,170,125];delta[ref&~visible]=[240,80,80];delta[visible&~ref]=[80,140,245]
    return src,Image.fromarray(hair),Image.fromarray(assy),Image.fromarray(delta),score
W=320;panel=Image.new("RGB",(4*W,10*(W+28)),(28,33,39));dr=ImageDraw.Draw(panel);scores={}
for j,n in enumerate(names):
    src,alone,assy,diff,score=render(V[n],W);scores[n]=score
    for k,(im,label) in enumerate([(src,n+" | source"),(alone,"single carved hair"),(assy,"approved head assembly"),(diff,"visible IoU %.1f%%"%(100*score))]):
        x=k*W;y=j*(W+28);dr.text((x+4,y+6),label,fill="white");panel.paste(im,(x+(W-im.width)//2,y+28+(W-im.height)//2))
panel.save(O/"P518_hair_comparison.jpg",quality=94)
# Angular inspection at 1 degree; compact silhouette contact sheets at 15 degrees.
checks={}
for axis in ("horizontal","vertical"):
    sheet=Image.new("RGB",(6*160,4*178),(28,33,39));dd=ImageDraw.Draw(sheet);rows=[]
    for deg in range(360):
        a,e=np.radians([deg,0] if axis=="horizontal" else [0,deg]);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
        r=np.array([np.cos(a),np.sin(a),0.]);u=np.cross(d,r);dv=Vector(-d);N=48;mask=np.zeros((N,N),bool)
        for y,b in enumerate(np.linspace(.65,-.65,N)):
            for x,c in enumerate(np.linspace(-.65,.65,N)):
                q,_,_,_=tree.ray_cast(Vector(np.array([0,0,-.48])+r*c+u*b+d*2),dv,4);mask[y,x]=q is not None
        rows.append({"degree":deg,"foreground_pixels":int(mask.sum())})
        if deg%15==0:
            k=deg//15;xx=k%6*160;yy=k//6*178;im=Image.fromarray(np.uint8(mask)*220).resize((160,160),Image.Resampling.NEAREST);sheet.paste(im,(xx,yy+18));dd.text((xx+4,yy+3),str(deg)+" deg",fill="white")
    sheet.save(O/("P518_"+axis+"_360_review.jpg"),quality=92);checks[axis]=rows
mean=float(np.mean(list(scores.values())))
quality=bool(manifest["source_report"]["strict_input_pass"] and len(scores)==10 and min(scores.values())>=.95 and deep==0)
# Do not segment a failed outer envelope. Dynamic runtime spring behavior
# requires an engine-side implementation; a static GLB cannot supply gravity.
audit={"revision":"P518","head_artifact_run":int(os.environ.get("HEAD_RUN","48489153856")),"head_mesh_unchanged":True,"hair_source":"P518 registered candidate PNG","source_registration":manifest["source_report"],"working_long_edge":4096,"grid_pitch":step,"directions":names,"camera_registration_estimated":True,"source_resolution":measure,"coarse_regression":trials,"selected":best,"visible_hair_iou":scores,"mean_iou":mean,"components":components,"hair_vertices":len(p),"hair_faces":len(f),"inside_nearest_voxel_fraction":float(inside.mean()),"sample_deep_collision_fraction":deep,"inspection":checks,"ribbon_in_same_carved_volume":True,"ribbon_shape_separately_verified":False,"quality_pass":quality,"parts_split":False,"gravity_implemented":False,"releaseApproved":False}
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P518_COMPLETE",mean,scores,deep,quality,flush=True)
