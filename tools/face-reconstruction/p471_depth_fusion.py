"""P471 experimental depth-fusion candidate on actual matching bald head.
Relative depth is calibrated against mesh ray intersections on visible skin.
No fallback cap, invented strands, or previous hair mesh. Review only.
"""
import os,json,math
from pathlib import Path
import bpy
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(os.environ["GROOM_OUT"]).resolve()
A=json.loads((O/"analysis.json").read_text())
assert A["inference_complete"] and A["inferred_maps"]==18
A.update({"reconstruction":"relative depth calibration + multi-view depth-band fusion, actual scalp exclusion","geometry_generated":False,"quality_pass":False,"releaseApproved":False,"calibration":{},"quality_views":{}})
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
bpy.ops.wm.open_mainfile(filepath=str(Path(os.environ["GROOM_FACE_BLEND"]).resolve()))
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects[os.environ.get("GROOM_SKIN_OBJECT","Character_skin_continuous")]
assert skin.type=="MESH"
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
assert skin in faceparts
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices],dtype=float)
tree=BVHTree.FromPolygons([Vector(x) for x in head],[tuple(p.vertices) for p in me.polygons])
ev.to_mesh_clear()
H=float(np.ptp(head[:,2]));assert H>.1
# Camera-facing direction, right, up. Profile with nose on left is viewed
# from +X, with +Y on screen right. No assumption of identical image zoom.
dirs={"front":((0,-1,0),(1,0,0),(0,0,1)),
      "left":((1,0,0),(0,1,0),(0,0,1)),
      "right":((-1,0,0),(0,-1,0),(0,0,1)),
      "back":((0,1,0),(-1,0,0),(0,0,1)),
      "top":((0,0,1),(1,0,0),(0,1,0)),
      "bottom":((0,0,-1),(1,0,0),(0,-1,0))}
S=512
views={}
def bbox(m):
    y,x=np.where(m);return float(x.min()),float(y.min()),float(x.max()),float(y.max())
def transform(p,M):
    return p@M[:,:2].T+M[:,2]
def project(v,q):
    xy=np.column_stack(((q@v["right"]-v["rmin"])/v["sx"]+v["x0"],v["y1"]-(q@v["up"]-v["umin"])/v["sy"]))
    return transform(xy,v["MB"])
def sample(a,xy,order=1,cval=0):
    return ndi.map_coordinates(a,[xy[:,1],xy[:,0]],order=order,mode="constant",cval=cval,prefilter=False)
def sdf(m):
    return (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)).astype(np.float32)
for n,(dd,rr,uu) in dirs.items():
    if n in ("top","bottom"):
        # Polar inputs provide depth diagnostics. They do not share a
        # trustworthy lower-face registration anchor, so not fused yet.
        A["calibration"][n]={"accepted":False,"reason":"polar registration not validated"}
        continue
    rec=A["views"][n]
    if not rec["hair_alignment"]["accepted"] or not rec["bald_alignment"]["accepted"]:
        A["calibration"][n]={"accepted":False,"reason":"source registration gate"};continue
    data=np.load(O/(n+".npz"))
    d,right,up=map(lambda x:np.array(x,dtype=float),(dd,rr,uu))
    b=data["bald_mask"];fm=data["full_mask"];hm=data["hair_mask"];dep=data["depth"];rgb=data["rgb"]
    x0,y0,x1,y1=bbox(b);rmin,rmax=float((head@right).min()),float((head@right).max());umin,umax=float((head@up).min()),float((head@up).max())
    sx=(rmax-rmin)/(x1-x0);sy=(umax-umin)/(y1-y0);MB=data["MB"]
    if n=="back":
        # Rear hair obscures most scalp landmarks. Match the visible lower
        # neck boundaries, not arbitrary same-colour patches inside hair.
        # Fit source rows relative to bottom foreground anchor; only rows
        # with uncontaminated visible left/right neck boundaries are usable.
        fx0,fy0,fx1,fy1=bbox(fm)
        visible=fm&~ndi.binary_dilation(hm,iterations=2)
        anchors=[]
        for j in range(int(fy1-.24*(fy1-fy0)),int(fy1)-2):
            xx=np.flatnonzero(fm[j])
            if len(xx)<30:continue
            l,r=int(xx[0]),int(xx[-1])
            if visible[j,l:min(r+1,l+8)].mean()<.75 or visible[j,max(l,r-7):r+1].mean()<.75:continue
            anchors.append((j,l,r))
        fits=[]
        for scale in np.linspace(.72,1.28,113):
            for dy in range(-8,9,2):
                ty=fy1-scale*y1+dy
                pairs=[]
                for j,l,r in anchors:
                    bj=round((j-ty)/scale)
                    if not 0<=bj<S:continue
                    xx=np.flatnonzero(b[bj])
                    if len(xx)<20:continue
                    pairs.append((l,r,scale*xx[0],scale*xx[-1]))
                if len(pairs)<5:continue
                p=np.asarray(pairs,float)
                tx=float(np.median(np.r_[p[:,0]-p[:,2],p[:,1]-p[:,3]]))
                err=float(np.median(np.abs(np.r_[p[:,0]-p[:,2]-tx,p[:,1]-p[:,3]-tx])))
                # Prefer observed outline support rather than matching the
                # narrowest part of the neck to an unrelated crown feature.
                obj=err+2*(1-len(pairs)/max(1,len(anchors)))+.8*abs(dy)/8
                fits.append((obj,scale,tx,ty,err,len(pairs)))
        if fits:
            _,scale,tx,ty,err,count=min(fits,key=lambda q:q[0])
            A["rear_neck_registration"]={"candidate_matrix":[[float(scale),0.,tx],[0.,float(scale),float(ty)]],"boundary_error_px":err,"matched_rows":count,"available_rows":len(anchors),"old_matrix":MB.tolist()}
            if err<12 and count>=5:
                MB=np.array([[scale,0,tx],[0,scale,ty]],float)
                A["rear_neck_registration"]["used"]=True
    MI=np.linalg.inv(np.vstack([MB,[0,0,1]]))[:2]
    v={"d":d,"right":right,"up":up,"x0":x0,"y1":y1,"rmin":rmin,"umin":umin,"sx":sx,"sy":sy,"MB":MB,"MI":MI,"fm":fm,"hm":hm,"rgb":rgb,"depth":dep}
    # Fit affine relative inverse-depth scale and shift to true visible
    # skin intersections. Reserve deterministic holdout samples.
    cal=ndi.binary_erosion(fm&~ndi.binary_dilation(hm,iterations=9),iterations=5)
    iy,ix=np.where(cal);idx=np.arange(0,len(ix),max(1,len(ix)//6000))
    xy=np.column_stack((ix[idx],iy[idx]));bxy=transform(xy,MI)
    ok=sample(b.astype(np.float32),bxy)>.95
    xy=xy[ok];bxy=bxy[ok];targets=[];raw=[]
    for p,bp in zip(xy,bxy):
        r=rmin+(bp[0]-x0)*sx;u=umin+(y1-bp[1])*sy
        start=right*r+up*u+d*(float((head@d).max())+H)
        hit,no,_,_=tree.ray_cast(Vector(start),Vector(-d),3*H)
        if hit is not None:
            targets.append(float(np.dot(hit,d)));raw.append(float(dep[int(p[1]),int(p[0])]))
    x=np.array(raw);y=np.array(targets)
    if len(x)<80 or np.std(x)<1e-5 or np.ptp(y)<.025*H:
        A["calibration"][n]={"accepted":False,"reason":"insufficient skin depth anchors","samples":len(x)};print("CALIBRATION",n,A["calibration"][n],flush=True);save();continue
    ix=np.arange(len(x));train=ix%5!=0;test=~train
    X=np.column_stack((x,np.ones(len(x))));keep=train.copy()
    for _ in range(4):
        slope,intercept=np.linalg.lstsq(X[keep],y[keep],rcond=None)[0]
        residual=np.abs(X@np.array([slope,intercept])-y)
        med=np.median(residual[keep]);new=train&(residual<max(.018*H,2.8*med))
        if new.sum()<40:break
        keep=new
    pred=X@np.array([slope,intercept])
    mae=float(np.median(np.abs(pred[test]-y[test]))/H)
    corr=float(np.corrcoef(x[test],y[test])[0,1]);corr=corr if np.isfinite(corr) else 0.
    accepted=bool(slope>0 and mae<.065 and corr>.30)
    A["calibration"][n]={"accepted":accepted,"samples":len(x),"fit_samples":int(keep.sum()),"holdout_samples":int(test.sum()),"slope":float(slope),"intercept":float(intercept),"holdout_median_error_over_H":mae,"holdout_correlation":corr}
    if accepted:
        v["pred"]=(dep*slope+intercept).astype(np.float32);v["tol"]=max(.018,.9*mae)*H
        v["hair_sdf"]=sdf(hm)*min(sx,sy);v["full_sdf"]=sdf(fm)*min(sx,sy)
        views[n]=v
    print("CALIBRATION",n,A["calibration"][n],flush=True);save()
A["accepted_views"]=list(views);save()
# Do not silently invent unobserved rear/front volumes.
if len(views)<3 or not {"front","back"}.issubset(views):
    A["blocked_reason"]="Fewer than three calibrated views including front and back. No shape generated."
    save();raise RuntimeError(A["blocked_reason"])
# Back-project measured hair depth samples, use only bounded plausible points.
cloud=[]
for n,v in views.items():
    yy,xx=np.where(v["hm"]);sel=np.arange(0,len(xx),max(1,len(xx)//10000));xy=np.column_stack((xx[sel],yy[sel]));bxy=transform(xy,v["MI"])
    r=v["rmin"]+(bxy[:,0]-v["x0"])*v["sx"];u=v["umin"]+(v["y1"]-bxy[:,1])*v["sy"];depth=v["pred"][yy[sel],xx[sel]]
    pts=r[:,None]*v["right"]+u[:,None]*v["up"]+depth[:,None]*v["d"]
    low=head.min(0)-H*np.array([.45,.45,.35]);high=head.max(0)+H*np.array([.45,.45,.30])
    good=np.all((pts>low)&(pts<high),axis=1)
    cloud.append(pts[good])
    A["calibration"][n]["bounded_hair_depth_samples"]=int(good.sum())
cloud=np.concatenate(cloud);assert len(cloud)>500
lo=np.quantile(cloud,.002,axis=0)-.06*H;hi=np.quantile(cloud,.998,axis=0)+.06*H
step=max(H/145,float(np.max(hi-lo))/175)
dims=np.ceil((hi-lo)/step).astype(int)+1
assert np.prod(dims)<6500000 and min(dims)>8
axes=[lo[i]+np.arange(dims[i],dtype=np.float32)*step for i in range(3)]
q=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,3).astype(np.float32)
A["grid_voxels"]=dims.tolist()
# Fuse only narrow bands around observed depth. Other calibrated views
# can veto points lying outside the full silhouette or in front of their
# predicted visible surface. No extrusion of a 2D silhouette into a cap.
outer=np.full(len(q),H,np.float32);evidence=np.full(len(q),-H,np.float32);support_count=np.zeros(len(q),np.uint8)
for n,v in views.items():
    xy=project(v,q);z=q@v["d"];p=sample(v["pred"],xy,cval=-H*5)
    h=sample(v["hair_sdf"],xy,cval=-H);f=sample(v["full_sdf"],xy,cval=-H)
    tol=v["tol"];band=max(.022*H,tol*1.6)
    # narrow depth-supported solid, not a fabricated volumetric mass
    ev=np.minimum(h+.003*H,band-np.abs(p-z))
    evidence=np.maximum(evidence,ev)
    support_count+=(ev>0)
    outer=np.minimum(outer,np.minimum(f+.012*H,p-z+max(.025*H,2*tol)))
field=np.minimum(evidence,outer)
A["depth_supported_voxels_before_scalp"]=int((field>0).sum())
A["multiple_depth_support_voxels"]=int(((field>0)&(support_count>1)).sum())
# Subtract actual existing skin mesh, never replace it with an ellipsoid.
for i in np.flatnonzero(field>-.012*H):
    hit,no,_,dist=tree.find_nearest(Vector(q[i]))
    if hit is not None:
        sig=float((Vector(q[i])-hit).dot(no))
        field[i]=min(field[i],sig-.002*H)
del q,evidence,outer,support_count
field=ndi.gaussian_filter(field.reshape(tuple(dims)),.8)
lab,k=ndi.label(field>0);cnt=np.bincount(lab.ravel());cnt[0]=0
keep=cnt>=max(12,int((field>0).sum()*.00015));keep[0]=False
field[(field>0)&~keep[lab]]=-step
for i in range(3):
    idx=[slice(None)]*3;idx[i]=0;field[tuple(idx)]=-step;idx[i]=-1;field[tuple(idx)]=-step
if (field>0).sum()<200:
    A["blocked_reason"]="Insufficient consistent hair volume after actual scalp exclusion";save();raise RuntimeError(A["blocked_reason"])
verts,faces,_,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False)
verts+=lo
cent=verts[faces].mean(1);norm=np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]])
norm/=np.maximum(1e-10,np.linalg.norm(norm,axis=1,keepdims=True))
def val(p):return ndi.map_coordinates(field,((p-lo)/step).T,order=1,mode="nearest")
rev=val(cent+norm*step)>val(cent-norm*step);faces[rev]=faces[rev][:,::-1]
me=bpy.data.meshes.new("Depth-supported hair surface");me.from_pydata(verts.tolist(),[],faces.tolist());me.update()
ob=bpy.data.objects.new("P471_depth_fused_hair_review",me);scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
if len(me.polygons)>110000:
    mod=ob.modifiers.new("Review triangle budget","DECIMATE");mod.ratio=110000/len(me.polygons);bpy.ops.object.modifier_apply(modifier=mod.name)
me=ob.data
# Blend actual source colour only where depth, view angle and interior
# hair mask agree. No sampled background or image-edge UV stretching.
p=np.array([tuple(v.co) for v in me.vertices]);norm=np.array([tuple(v.normal) for v in me.vertices])
acc=np.zeros((len(p),3));weights=np.zeros(len(p));colors=[]
for n,v in views.items():
    rgb=v["rgb"].astype(np.float32)/255;rr,gg,bb=np.moveaxis(rgb,2,0)
    clean=ndi.binary_erosion(v["hm"],iterations=4)&~((gg>rr+.055)&(gg>bb+.055))
    colors.append(rgb[clean][::12])
    xy=project(v,p);safe=sample(clean.astype(np.float32),xy)>.99
    dist=np.abs(sample(v["pred"],xy,cval=-H*5)-p@v["d"])
    w=np.maximum(0,norm@v["d"])**2*np.exp(-(dist/max(.012*H,v["tol"]))**2)*safe
    for i in range(3):acc[:,i]+=w*sample(rgb[:,:,i],xy)
    weights+=w
colors=np.concatenate(colors);assert len(colors)>100
fallback=np.median(colors,axis=0)
c=np.tile(fallback,(len(p),1));good=weights>.03;c[good]=acc[good]/weights[good,None]
A["vertex_color_observed_fraction"]=float(good.mean())
# Workbench-free GLB shader with exported vertex colour.
col=me.color_attributes.new(name="HairColor",type="FLOAT_COLOR",domain="POINT")
linear=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
col.data.foreach_set("color",np.column_stack((linear,np.ones(len(c)))).astype(np.float32).ravel())
mat=bpy.data.materials.new("Depth supported source color");mat.use_nodes=True
bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.53
node=mat.node_tree.nodes.new("ShaderNodeVertexColor");node.layer_name="HairColor";mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);me.materials.append(mat)
for f in me.polygons:f.use_smooth=True
# Independent connected components only. Not claimed to be semantic locks.
bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.separate(type="LOOSE");bpy.ops.object.mode_set(mode="OBJECT")
hair=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("P471_depth_fused_hair_review")]
assert hair
# Evaluate actual visible hair silhouette, with head occlusion, in every
# accepted input view. Both a geometric candidate and failure audit remain.
hv=[];hf=[]
for o in hair:
    off=len(hv);hv.extend([o.matrix_world@v.co for v in o.data.vertices]);hf.extend([tuple(off+i for i in f.vertices) for f in o.data.polygons])
htree=BVHTree.FromPolygons(hv,hf)
for n,v in views.items():
    size=256;yy,xx=np.mgrid[:size,:size];xy=np.column_stack((xx.ravel()*2+.5,yy.ravel()*2+.5));bxy=transform(xy,v["MI"])
    r=v["rmin"]+(bxy[:,0]-v["x0"])*v["sx"];u=v["umin"]+(v["y1"]-bxy[:,1])*v["sy"]
    mask=np.zeros(len(xy),bool);start_depth=float((head@v["d"]).max())+2*H
    direction=Vector(-v["d"])
    for i in range(len(xy)):
        start=Vector(r[i]*v["right"]+u[i]*v["up"]+v["d"]*start_depth)
        hit,_,_,dh=htree.ray_cast(start,direction,4*H)
        if hit is None:continue
        skinhit,_,_,ds=tree.ray_cast(start,direction,4*H)
        mask[i]=skinhit is None or dh<ds
    target=sample(v["hm"].astype(np.float32),xy)>.5
    inter=int((mask&target).sum());union=int((mask|target).sum())
    iou=float(inter/max(1,union))
    A["quality_views"][n]={"visible_hair_iou":iou,"target_pixels":int(target.sum()),"rendered_pixels":int(mask.sum()),"missing_pixels":int((target&~mask).sum()),"extra_pixels":int((mask&~target).sum())}
    from PIL import Image
    pic=np.zeros((len(xy),3),np.uint8)+38;pic[target&mask]=[150,150,150];pic[target&~mask]=[230,70,55];pic[mask&~target]=[50,140,235]
    Image.fromarray(pic.reshape(size,size,3)).save(O/(n+"_fit.png"))
    save()
# Export assembled review even if visual gate fails. No production release.
for o in list(scene.objects):
    if o.type=="MESH" and o not in faceparts+hair:bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in faceparts+hair:o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=skin
A["geometry_generated"]=True;A["hair_components"]=len(hair)
A["quality_pass"]=bool(len(views)==4 and all(r["visible_hair_iou"]>=.90 for r in A["quality_views"].values()))
A["limitations"]=["Relative depth not a calibrated scan; source view inconsistency can block reconstruction","Only calibrated vertical views fused; top/bottom are diagnostic","Connected components are not recovered semantic hair strands; no braid/ribbon rig or dynamics","Vertex colour only; non-observed points use clean median source colour","Silhouette score is not photorealism or collision certification"]
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P471_assembled_depth_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["completed"]=True;save()
if not A["quality_pass"]:raise RuntimeError("Review geometry exported, but source silhouette quality gate failed.")
