"""P476 experimental depth-fusion candidate on actual matching bald head.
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
A.update({"revision":"P476","reconstruction":"relative depth calibration + multi-view depth-band fusion, actual scalp exclusion","geometry_generated":False,"quality_pass":False,"releaseApproved":False,"calibration":{},"quality_views":{}})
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

# Top input is an elevated perspective (nose visible at bottom), not a
# literal orthographic overhead. Fit elevation to actual bald silhouette.
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw
def hull_image(points,side=128):
    p=np.asarray(points);h=ConvexHull(p);im=Image.new("1",(side,side))
    ImageDraw.Draw(im).polygon([tuple(x) for x in p[h.vertices]],fill=1)
    return np.asarray(im,dtype=bool)
td=np.load(O/"top.npz");tb=td["bald_mask"];tf=td["full_mask"];th=td["hair_mask"]
x0,y0,x1,y1=bbox(tb);right=np.array([1.,0,0])
# Evaluate shape at a held resolution; use the real head mesh projection
# and penalize anisotropic stretch. Top source has no common neck anchor.
target=np.asarray(Image.fromarray(tb.astype(np.uint8)*255).resize((128,128),Image.Resampling.NEAREST))>0
fits=[]
for el in np.linspace(42,90,25):
    a=math.radians(el);d=np.array([0.,-math.cos(a),math.sin(a)]);up=np.array([0.,math.sin(a),math.cos(a)])
    r=head@right;u=head@up
    r0,r1=float(r.min()),float(r.max());u0,u1=float(u.min()),float(u.max())
    sx=(r1-r0)/(x1-x0);sy=(u1-u0)/(y1-y0)
    if min(sx,sy)<=0:continue
    p=np.column_stack(((r-r0)/sx+x0,y1-(u-u0)/sy))
    mask=hull_image(p/4,128);iou=float((mask&target).sum()/max(1,(mask|target).sum()))
    score=iou-.15*abs(math.log(sx/sy))
    fits.append((score,el,d,up,r0,u0,sx,sy,iou))
assert fits
_,el,d,up,rmin,umin,sx,sy,top_iou=max(fits,key=lambda x:x[0])
# Register lower visible tip (forehead/nose) instead of a patch anywhere
# in the crown. Full and bald top view have almost identical source scale.
fx0,fy0,fx1,fy1=bbox(tf);visible=tf&~ndi.binary_dilation(th,iterations=3)
anchors=[]
for j in range(int(fy1-.13*(fy1-fy0)),int(fy1)-1):
    xx=np.flatnonzero(tf[j])
    if len(xx)<12:continue
    l,r=int(xx[0]),int(xx[-1])
    if visible[j,l:min(r+1,l+5)].mean()<.8 or visible[j,max(l,r-4):r+1].mean()<.8:continue
    anchors.append((j,l,r))
fits2=[]
for sc in np.linspace(.84,1.12,57):
    ty=fy1-sc*y1
    rows=[]
    for j,l,r in anchors:
        jj=round((j-ty)/sc)
        if jj<0 or jj>=S:continue
        xx=np.flatnonzero(tb[jj])
        if len(xx)<8:continue
        rows.append((l,r,sc*xx[0],sc*xx[-1]))
    if len(rows)<6:continue
    p=np.array(rows);tx=float(np.median(np.r_[p[:,0]-p[:,2],p[:,1]-p[:,3]]))
    err=float(np.median(np.abs(np.r_[p[:,0]-p[:,2]-tx,p[:,1]-p[:,3]-tx])))
    fits2.append((err+.6*abs(sc-1),sc,tx,ty,err,len(rows)))
if fits2:
    _,sc,tx,ty,top_err,top_rows=min(fits2,key=lambda x:x[0])
else:
    sc=1.;tx=(fx0+fx1-x0-x1)*.5;ty=fy1-y1;top_err=999.;top_rows=0
MB=np.array([[sc,0,tx],[0,sc,ty]],float);MI=np.linalg.inv(np.vstack([MB,[0,0,1]]))[:2]
tv={"d":d,"right":right,"up":up,"x0":x0,"y1":y1,"rmin":rmin,"umin":umin,"sx":sx,"sy":sy,"MB":MB,"MI":MI,"fm":tf,"hm":th,"rgb":td["rgb"],"depth":td["depth"]}
top_ok=bool(top_iou>.70 and top_err<12 and top_rows>=6 and A["views"]["top"]["hair_alignment"]["accepted"])
A["top_registration"]={"elevation_deg":float(el),"bald_convex_silhouette_iou":top_iou,"tip_boundary_error_px":top_err,"tip_rows":top_rows,"matrix":MB.tolist(),"accepted":top_ok}
def scalp_map(v,size=256):
    yy,xx=np.mgrid[:size,:size];xy=np.column_stack((xx.ravel()*S/size+.5,yy.ravel()*S/size+.5))
    bxy=transform(xy,v["MI"]);r=v["rmin"]+(bxy[:,0]-v["x0"])*v["sx"];u=v["umin"]+(v["y1"]-bxy[:,1])*v["sy"]
    z0=float((head@v["d"]).max())+H;direct=Vector(-v["d"]);out=np.full(len(xy),-5*H,np.float32)
    for i in range(len(xy)):
        hit,_,_,_=tree.ray_cast(Vector(r[i]*v["right"]+u[i]*v["up"]+z0*v["d"]),direct,4*H)
        if hit is not None:out[i]=float(np.dot(hit,v["d"]))
    return out.reshape(size,size)
if top_ok:
    # Fit actual full-image top relative depth using visible skin pixels.
    # If not reliable, only the top mask and observed skin projection are
    # used; no metric AI depth is claimed in that case.
    sm=scalp_map(tv)
    yy,xx=np.mgrid[:256,:256];xy=np.column_stack((xx.ravel()*2+.5,yy.ravel()*2+.5))
    valid=(sample(ndi.binary_erosion(visible,iterations=3).astype(np.float32),xy)>.99)&(sm.ravel()>-4*H)
    raw=sample(tv["depth"],xy)[valid];truth=sm.ravel()[valid]
    accepted=False;rec={"accepted":False,"samples":int(len(raw)),"role":"top silhouette only"}
    if len(raw)>=80 and np.std(raw)>1e-5 and np.ptp(truth)>.025*H:
        k=np.arange(len(raw));train=k%5!=0;test=~train
        X=np.column_stack((raw,np.ones(len(raw))))
        slope,intercept=np.linalg.lstsq(X[train],truth[train],rcond=None)[0]
        mae=float(np.median(np.abs(X[test]@np.array([slope,intercept])-truth[test]))/H)
        corr=float(np.corrcoef(raw[test],truth[test])[0,1]);corr=corr if np.isfinite(corr) else 0.
        accepted=bool(slope>0 and mae<.065 and corr>.30)
        rec.update({"accepted":accepted,"slope":float(slope),"intercept":float(intercept),"holdout_median_error_over_H":mae,"holdout_correlation":corr,"role":"depth plus silhouette" if accepted else "top silhouette only"})
        if accepted:
            tv["pred"]=(tv["depth"]*slope+intercept).astype(np.float32)
            tv["tol"]=max(.018,.9*mae)*H
            tv["hair_sdf"]=sdf(th)*min(sx,sy);tv["full_sdf"]=sdf(tf)*min(sx,sy)
            views["top"]=tv
    A["calibration"]["top"]=rec
    tv["scalp_map"]=sm
else:
    A["calibration"]["top"]={"accepted":False,"reason":"top silhouette registration gate"}
A["top_mask_used"]=top_ok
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

# Preserve actual crown bounds even when vertical depth has no samples.
# Denser grid, limited by voxel count; no upsampling claim for source.
lo=np.minimum(np.quantile(cloud,.001,axis=0)-.07*H,head.min(0)-.035*H)
hi=np.maximum(np.quantile(cloud,.999,axis=0)+.07*H,head.max(0)+.065*H)
step=max(H/205,float(np.max(hi-lo))/220)
dims=np.ceil((hi-lo)/step).astype(int)+1
while np.prod(dims)>11000000:
    step*=1.06;dims=np.ceil((hi-lo)/step).astype(int)+1
assert min(dims)>8
axes=[lo[i]+np.arange(dims[i],dtype=np.float32)*step for i in range(3)]
q=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,3).astype(np.float32)
A["grid_voxels"]=dims.tolist();A["voxel_pitch_over_H"]=float(step/H)
# One inconsistent relative-depth view can erase a whole region.
# Retain strict original candidate as seed; separate conservative
# multi-view repair pool, constrained by scalp and observed silhouettes.
outer=np.full(len(q),H,np.float32);free1=np.full(len(q),H,np.float32);free2=free1.copy()
evidence=np.full(len(q),-H,np.float32);broad=evidence.copy()
support=np.zeros(len(q),np.uint8);maskcount=support.copy();outside=support.copy()
allviews=dict(views)
if top_ok:allviews["top"]=tv
for n,v in allviews.items():
    xy=project(v,q)
    h=sample(sdf(v["hm"])*min(v["sx"],v["sy"]),xy,cval=-H)
    f=sample(sdf(v["fm"])*min(v["sx"],v["sy"]),xy,cval=-H)
    maskcount+=(h>-.002*H);outside+=(f<-.018*H)
    outer=np.minimum(outer,f+.012*H)
    if n not in views:continue
    p=sample(v["pred"],xy,cval=-H*5);z=q@v["d"];tol=v["tol"]
    ev=np.minimum(h+.003*H,max(.022*H,tol*1.6)-np.abs(p-z))
    evidence=np.maximum(evidence,ev);support+=(ev>0)
    broad=np.maximum(broad,np.minimum(h+.002*H,max(.058*H,2.5*tol)-np.abs(p-z)))
    free=p-z+max(.025*H,2*tol)
    free2=np.minimum(free2,np.maximum(free1,free));free1=np.minimum(free1,free)
seed=np.minimum(np.minimum(evidence,outer),free1)
# Build sparse admissible pool. Crown can be repaired without calibrated
# top depth only if source top hair and vertical hair masks agree.
crown=np.zeros(len(q),bool)
if top_ok:
    xy=project(tv,q)
    crown=(sample(tv["hm"].astype(np.float32),xy)>.98)&(q[:,2]>head[:,2].min()+.58*H)&(maskcount>=2)
pool=(outside==0)&(maskcount>=2)&((broad>-.008*H)|crown)&(free2>-.012*H)
ids=np.flatnonzero(pool|(seed>-.012*H));pts=q[ids]
A["candidate_voxels"]=int(len(ids));A["depth_supported_voxels_before_scalp"]=int((seed>0).sum())
A["multiple_depth_support_voxels"]=int(((seed>0)&(support>1)).sum())
del q,outer,free1,free2,outside,support,pool
dist=np.full(len(ids),-H,np.float32);sgn=dist.copy()
for k,p in enumerate(pts):
    hit,no,_,dd=tree.find_nearest(Vector(p))
    if hit is not None:
        dist[k]=dd;sgn[k]=float((Vector(p)-hit).dot(no))
# Keep only exterior; repair distance limited to scalp, or a genuine
# calibrated hair-depth sample (hanging strands, nape and ribbon).
valid=(sgn>.002*H)&((dist<.095*H)|(broad[ids]>.002*H))
base=(seed[ids]>0)&(sgn>.002*H)
# Compute actual scalp occlusion maps at 256², then project the sparse
# candidate set. A voxel visibly crossing an observed skin pixel is
# vetoed for repair, not silently painted as hair.
pixmaps={};vismaps={};targetmaps={};bad=np.zeros(len(ids),np.uint8);good=np.zeros(len(ids),np.uint8);face_veto=np.zeros(len(ids),bool);side_veto=np.zeros(len(ids),bool)
for n,v in allviews.items():
    sm=v.get("scalp_map")
    if sm is None:sm=scalp_map(v)
    xy=project(v,pts);pix=np.floor(xy/2).astype(np.int32)
    inside=np.all((pix>=0)&(pix<256),axis=1)
    ix=np.clip(pix[:,0],0,255);iy=np.clip(pix[:,1],0,255);flat=iy*256+ix
    front=inside&((pts@v["d"])>sm[iy,ix]+.001*H)
    # Source mask eroded for veto: tolerate registration at its boundary.
    hm=sample(v["hm"].astype(np.float32),xy)>.5
    clear=sample(ndi.binary_erosion(v["fm"]&~ndi.binary_dilation(v["hm"],iterations=4),iterations=2).astype(np.float32),xy)>.95
    bad+=(front&clear);good+=(front&hm)
    # The old seed was exempt from skin veto, leaving visible fragments
    # over the cheek, eye and neck. Apply the same evidence to seeds.
    if n=="front":
        # Limit hard removal to well inside the non-hair region.
        # This preserves thin source wisps and small registration errors.
        gap=sample(ndi.distance_transform_edt(~v["hm"]).astype(np.float32),xy,cval=50)
        face_veto=front&clear&(gap>6)
        # Also veto clearly outside the frontal hair silhouette; rear
        # components occluded by actual head are NOT deleted.
        face_veto|=front&(gap>11)&(sample(v["hm"].astype(np.float32),xy)<.01)
    if n in ("left","right"):
        gap=sample(ndi.distance_transform_edt(~v["hm"]).astype(np.float32),xy,cval=50)
        side_veto|=front&clear&(gap>14)
    yy,xx=np.mgrid[:256,:256]
    targetmaps[n]=sample(v["hm"].astype(np.float32),np.column_stack((xx.ravel()*2+.5,yy.ravel()*2+.5)))>.5
    pixmaps[n]=flat;vismaps[n]=front
A["front_veto_seed_voxels"]=int((base&face_veto).sum())
A["side_veto_seed_voxels"]=int((base&side_veto).sum())
base&=~face_veto&~side_veto&(bad<2)&(good>=1)
# Keep evidence-supported fine locks even when they are only visible from
# one camera; weak single-view repair voxels must be close to the scalp
# and the observed depth band.
strong=(broad[ids]>.016*H)
valid&=(bad==0)&~face_veto&~side_veto&((good>=2)|((good>=1)&strong&(dist<.065*H)))
# Thin scalp-constrained repair only; prioritize points supported by
# measured depth and more than one visible source ray.
repair=valid&~base
score=(np.clip(broad[ids]/H,-.12,.08)*8+good*.22+maskcount[ids]*.12-np.maximum(0,dist/H-.045)*1.2).astype(np.float32)
active=base.copy()
A["repair_iterations"]=[]
def coverage(active,n):
    covered=np.zeros(65536,bool);m=active&vismaps[n]
    covered[pixmaps[n][m]]=True;return covered
def metrics(active):
    ret={}
    for n,t in targetmaps.items():
        c=coverage(active,n);ret[n]={"iou":float((c&t).sum()/max(1,(c|t).sum())),"missing":int((t&~c).sum()),"extra":int((c&~t).sum())}
    return ret
A["voxel_projection_before_repair"]=metrics(active)
# Remove isolated seed extras only if not required by any observed ray.
# For each missing image ray choose the strongest supported voxel,
# grow just one neighbour in the admitted pool, and re-evaluate.
# Do not accept a regression in aggregate projected silhouette.
best=float(np.mean([v["iou"] for v in metrics(active).values()]))
for iteration in range(5):
    proposal=active.copy()
    for n,t in targetmaps.items():
        missing=t&~coverage(proposal,n)
        can=np.flatnonzero(repair&~proposal&vismaps[n]&missing[pixmaps[n]])
        if not len(can):continue
        p=pixmaps[n][can]
        order=np.lexsort((-score[can],p));p=p[order];can=can[order]
        selected=can[np.r_[True,p[1:]!=p[:-1]]]
        proposal[selected]=True
    # Neighbourhood regularity prevents isolated one-voxel fragments.
    vol=np.zeros(int(np.prod(dims)),bool);vol[ids[proposal]]=True
    grow=ndi.binary_dilation(vol.reshape(tuple(dims)),iterations=1).ravel()[ids]
    proposal|=grow&repair&((good>=2)|strong)
    m=metrics(proposal);avg=float(np.mean([v["iou"] for v in m.values()]))
    A["repair_iterations"].append({"iteration":iteration+1,"added_voxels":int((proposal&~active).sum()),"projected_iou":avg,"accepted":bool(avg>best+1e-5),"views":m})
    if avg<=best+1e-5:break
    active=proposal;best=avg
A["voxel_projection_after_repair"]=metrics(active)
A["repair_added_voxels"]=int((active&~base).sum());save()


# P476: reconstruct a continuous implicit cubic B-spline surface.
# AI depth fusion is a measurement, not the final triangle surface.
# Use tensor-product cubic basis on a reduced control lattice. Evaluate
# several lattice spacings against the five source silhouettes.
shape=tuple(dims);N=int(np.prod(dims))
allowed=np.zeros(N,bool);allowed[ids[valid|base]]=True;allowed=allowed.reshape(shape)
raw=np.zeros(N,bool);raw[ids[active]]=True;raw=raw.reshape(shape)
# Store the exterior and evidence constraints as continuous signed fields
# rather than clipping every triangle to a jagged binary voxel mask.
# Permit only a very narrow interpolation margin at evidence boundaries.
hard=np.zeros(N,bool);hard[ids[~face_veto&~side_veto&(sgn>.002*H)&(bad<2)&(good>=1)]]=True
hard=hard.reshape(shape)
def prune(volume):
    lab,k=ndi.label(volume,structure=ndi.generate_binary_structure(3,2))
    cnt=np.bincount(lab.ravel());cnt[0]=0
    li=lab.ravel()[ids]
    evid=np.bincount(li,weights=(strong&(good>=1)).astype(float),minlength=len(cnt))
    near=np.bincount(li,weights=(dist<.035*H).astype(float),minlength=len(cnt))
    # Require a meaningful connected volume; retain a separate slim
    # lock or ornament only when supported by observed depth.
    keep=(cnt>=max(90,int(volume.sum()*.00045)))|((cnt>=24)&(evid>=.65*cnt)&(near>=.12*cnt))
    keep[0]=False
    return volume&keep[lab],int((~keep[1:]).sum())
raw,removed0=prune(raw)
base_metrics=metrics(raw.ravel()[ids])
A["spline_baseline"]=base_metrics
A["initial_removed_components"]=removed0
def roughness(v):
    return float(sum(np.count_nonzero(np.diff(v.astype(np.int8),axis=i)) for i in range(3))/max(1,v.sum()))
rough0=roughness(raw)
# Remove long unsupported thin bridges and rings using local thickness
# and two-view/strong-depth evidence. Never remove an entire part only
# because it is thin: narrow measured locks are protected.
thickness=ndi.distance_transform_edt(raw).astype(np.float32)
trusted=np.zeros(N,bool)
trusted[ids[active&((good>=2)|(strong&(dist<.065*H)))]]=True
trusted=trusted.reshape(shape)
opened=ndi.binary_opening(raw,structure=ndi.generate_binary_structure(3,1),iterations=2)
retain=raw&(opened|(thickness>=2.0)|trusted)
# Protect thin source-supported strands connected to credible bulk.
retain|=raw&ndi.binary_dilation(opened,iterations=1)
retain,removed1=prune(retain)
A["thin_unsupported_removed_voxels"]=int((raw&~retain).sum())
A["thin_cleanup_removed_components"]=removed1
# Repair sub-grid cracks before fitting. This is not a full-head fill:
# the candidate region is bounded by the source evidence mask.
clean=ndi.binary_closing(retain,structure=ndi.generate_binary_structure(3,1),iterations=2)&allowed
clean|=retain
# Scalar signed distance field in voxel units, then fit a lower-resolution
# cubic B-spline lattice by anti-aliased sampling and spline prefilter.
# The implicit zero level is the reconstructed continuous surface.
source=(ndi.distance_transform_edt(clean)-ndi.distance_transform_edt(~clean)).astype(np.float32)
# The admissible boundary itself is regularized, avoiding the staircase
# artifacts caused by hard intersection with P473's raw allowed mask.
lim=(ndi.distance_transform_edt(hard)-ndi.distance_transform_edt(~hard)).astype(np.float32)
lim=ndi.gaussian_filter(lim,1.25)+.55
# Never allow interpolation to create arbitrarily distant new volume.
near=ndi.distance_transform_edt(~clean).astype(np.float32)
lim=np.minimum(lim,2.2-near)
del thickness,opened,retain,trusted
A["spline_trials"]=[]
bestfield=None;bestscore=-1e10;bestmet=None;bestvol=None;best_spacing=None
# Explicit spline control coefficients: separable cubic B-spline
# prefilter on the reduced lattice, then cubic basis evaluation.
def cubic_field(a,spacing):
    filtered=ndi.gaussian_filter(a,max(.85,spacing*.48))
    coords=[np.linspace(0,n-1,max(4,int(math.ceil((n-1)/spacing))+1),dtype=np.float32) for n in shape]
    coarse=ndi.map_coordinates(filtered,np.meshgrid(*coords,indexing="ij"),order=1,mode="nearest",prefilter=False)
    coeff=ndi.spline_filter(coarse,order=3,output=np.float32,mode="mirror")
    target=[np.linspace(0,n-1,orig,dtype=np.float32) for n,orig in zip(coarse.shape,shape)]
    # Evaluate in slices to bound memory for high-resolution 3D grids.
    out=np.empty(shape,np.float32);yy,zz=np.meshgrid(target[1],target[2],indexing="ij")
    for i,x in enumerate(target[0]):
        out[i]=ndi.map_coordinates(coeff,[np.full_like(yy,x),yy,zz],order=3,mode="mirror",prefilter=False)
    return out,list(coarse.shape)
def objective(mm,rough):
    return float(np.mean([z["iou"] for z in mm.values()]))+.45*mm["front"]["iou"]-.000014*mm["front"]["extra"]-.075*rough
# Do not select the original voxel mesh as fallback. All candidates are
# spline surfaces; report review failure if the coverage guard is missed.
for spacing in (2.5,3.5,4.5):
    fitted,lattice=cubic_field(source,spacing)
    for offset in (.35,.75,1.15):
        # smooth minimum approximates intersection with evidence region
        # without a discontinuous cut at its boundary.
        v1=fitted+offset
        field0=.5*(v1+lim-np.sqrt((v1-lim)**2+.45**2))
        volume=(field0>0)
        volume,removed=prune(volume)
        # Delete entire unsupported components; retain fractional zero
        # level at component boundaries to keep smooth extracted normals.
        field0[(field0>0)&~volume]=-.35
        mm=metrics(volume.ravel()[ids]);rough=roughness(volume)
        missing_delta={n:int(mm[n]["missing"]-base_metrics[n]["missing"]) for n in mm}
        coverage_ok=all(missing_delta[n]<=max(200,.035*targetmaps[n].sum()) for n in mm)
        front_ok=mm["front"]["extra"]<=base_metrics["front"]["extra"]+100
        # Strict preference for no regression, but still export best
        # spline review if all candidates miss the coverage guard.
        rank=objective(mm,rough)-(0 if coverage_ok else .30)-(0 if front_ok else .15)
        A["spline_trials"].append({"control_pitch_voxels":spacing,"control_lattice":lattice,"offset_voxels":offset,"roughness":rough,"removed_components":removed,"coverage_guard":bool(coverage_ok),"front_guard":bool(front_ok),"missing_delta":missing_delta,"views":mm,"rank":rank})
        if rank>bestscore:
            bestscore=rank;bestfield=field0.astype(np.float32);bestmet=mm;bestvol=volume.copy();best_spacing=(spacing,offset,lattice,coverage_ok,front_ok)
    del fitted
assert bestfield is not None
A["spline_selected"]={"control_pitch_voxels":best_spacing[0],"offset_voxels":best_spacing[1],"control_lattice":best_spacing[2],"coverage_guard":bool(best_spacing[3]),"front_guard":bool(best_spacing[4]),"views":bestmet}
A["roughness_before"]=rough0;A["roughness_after"]=roughness(bestvol)
# Enforce actual scalp nonpenetration on continuous field near its zero
# level (including interpolated voxels outside the old sparse set).
# Nearest actual mesh normal supplies signed scalp clearance.
check=np.argwhere(bestfield>-.8)
for ijk in check:
    p=lo+ijk*step
    hit,no,_,dd=tree.find_nearest(Vector(p))
    if hit is not None:
        signed=float((Vector(p)-hit).dot(no))
        bestfield[tuple(ijk)]=min(bestfield[tuple(ijk)],(signed-.0015*H)/step)
field=bestfield*step
for i in range(3):
    idx=[slice(None)]*3;idx[i]=0;field[tuple(idx)]=-step;idx[i]=-1;field[tuple(idx)]=-step
A["spline_type"]="tensor-product cubic B-spline implicit signed-distance surface; not explicit strand curves"
save()
del seed,broad,maskcount,pts,dist,sgn,pixmaps,vismaps,targetmaps,raw,clean,source,lim,near,allowed,hard,bestvol,bestfield,check
if (field>0).sum()<200:
    A["blocked_reason"]="Insufficient consistent hair volume after actual scalp exclusion";save();raise RuntimeError(A["blocked_reason"])
verts,faces,_,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False)
verts+=lo
cent=verts[faces].mean(1);norm=np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]])
norm/=np.maximum(1e-10,np.linalg.norm(norm,axis=1,keepdims=True))
def val(p):return ndi.map_coordinates(field,((p-lo)/step).T,order=1,mode="nearest")
rev=val(cent+norm*step)>val(cent-norm*step);faces[rev]=faces[rev][:,::-1]

# P476: measured surface is a disposable guide ONLY. No guide triangles
# are exported. Lift observed 2D orientation fields into the guide tangent
# plane, trace independent cubic B-spline centerlines, and sweep tapered
# cross sections. This is a groom experiment, not an exact strand solver.
from scipy.spatial import cKDTree
from scipy.interpolate import splprep,splev
A["reconstruction"]="image-flow lifted to 3D depth guide, independent cubic spline swept locks"
A["guide_exported"]=False;A["whole_head_shell_exported"]=False
A["guide_triangles"]=int(len(faces))
# Blender's BVHTree expects native Python integers, not NumPy scalars.
verts=np.ascontiguousarray(verts,dtype=np.float64)
faces=np.ascontiguousarray(faces,dtype=np.int64)
assert np.isfinite(verts).all() and faces.ndim==2 and faces.shape[1]==3
assert int(faces.min())>=0 and int(faces.max())<len(verts), "Invalid guide triangle indices"
A["guide_index_validation"]={"vertices":len(verts),"triangles":len(faces),"min_index":int(faces.min()),"max_index":int(faces.max())}
save()
guide=BVHTree.FromPolygons([Vector(v) for v in verts.tolist()],faces.tolist(),all_triangles=True)
assert guide is not None
print("GUIDE_BVH_OK",A["guide_index_validation"],flush=True)
rng=np.random.default_rng(475)
tri=verts[faces];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(cross,axis=1)
nn=cross/np.maximum(area[:,None],1e-12)
# Deterministic uniform area samples; normals orient toward exterior.
count=min(82000,max(42000,int(area.sum()/(.0028*H)**2)))
pick=rng.choice(len(faces),size=count,p=area/area.sum())
uv=rng.random((count,2));uv[uv.sum(1)>1]=1-uv[uv.sum(1)>1]
P=tri[pick,0]+uv[:,0,None]*(tri[pick,1]-tri[pick,0])+uv[:,1,None]*(tri[pick,2]-tri[pick,0])
N=nn[pick].copy()
skin_dist=np.empty(count);skin_sign=np.empty(count);skin_normal=np.zeros_like(P)
for i,p in enumerate(P):
    hit,no,_,ds=tree.find_nearest(Vector(p))
    if hit is None:skin_dist[i]=H;skin_sign[i]=-H;continue
    skin_dist[i]=ds;skin_normal[i]=no;skin_sign[i]=float((Vector(p)-hit).dot(no))
# Observed exterior samples only. The guide's inward walls and double
# surfaces are not used as seeds merely because they are connected.
tensor=np.zeros((count,3,3),np.float32);weight=np.zeros(count)
color_sum=np.zeros((count,3));color_weight=np.zeros(count);view_count=np.zeros(count,np.int16);depth_count=view_count.copy()
blue_score=np.zeros(count);blue_weight=np.zeros(count);front_bad=np.zeros(count,bool);rear_observed=np.zeros(count,bool);top_observed=np.zeros(count,bool);seen_by={};seen_pixel={}
for n,v in allviews.items():
    xy=project(v,P);inside=np.all((xy>=0)&(xy<S-1),axis=1)
    hairm=sample(v["hm"].astype(np.float32),xy)>.92
    sm=v.get("scalp_map")
    if sm is None:sm=scalp_map(v)
    z=P@v["d"]
    sd=sample(sm,xy/2,cval=-5*H)
    exterior=inside&(z>sd+.001*H)
    nd=N@v["d"]
    if n=="front":
        gap=sample(ndi.distance_transform_edt(~v["hm"]).astype(np.float32),xy,cval=50)
        # A visible skin region is not an acceptable hair root/strand.
        front_bad=exterior&(gap>9)&(nd>.12)
    good=exterior&hairm&(nd>.12)&(skin_sign>-.001*H)
    # Require actual first visible guide hit, not a back wall or a
    # duplicate layer. Geometry that is hidden is not a source sample.
    for i in np.flatnonzero(good):
        hit,_,_,_=guide.ray_cast(Vector(P[i]+v["d"]*H),Vector(-v["d"]),2*H)
        if hit is None or (hit-Vector(P[i])).length>max(2.5*step,.009*H):good[i]=False
    if "pred" in v:
        dz=np.abs(sample(v["pred"],xy,cval=-5*H)-z)
        depth_good=good&(dz<max(.026*H,1.6*v["tol"]))
        confidence=np.exp(-(dz/max(.035*H,2.5*v["tol"]))**2)
        if n=="back":confidence=np.maximum(confidence,.22*good)
    else:
        depth_good=np.zeros(count,bool);confidence=np.full(count,.65)
    view_count+=good;depth_count+=depth_good
    # Rear hair volume and braids legitimately stand off from the scalp.
    # Direct first-hit silhouette evidence is retained independently of
    # the affine relative-depth confidence.
    if n=="back":rear_observed=good.copy()
    if n=="top":top_observed=good.copy()
    seen_by[n]=good.copy()
    px=np.clip(np.floor(xy/2).astype(np.int32),0,255)
    seen_pixel[n]=px[:,1]*256+px[:,0]
    rgb=v["rgb"].astype(np.float32)/255
    cc=np.column_stack([sample(rgb[:,:,j],xy) for j in range(3)])
    green=(cc[:,1]>cc[:,0]+.055)&(cc[:,1]>cc[:,2]+.055)
    good&=~green
    # Image structure-tensor direction, lifted through registered camera
    # affine into actual model units; orientation is unsigned.
    src=np.load(O/(n+".npz"));ang=src["flow"]
    cs=sample(np.cos(2*ang),xy);sn=sample(np.sin(2*ang),xy)
    angle=.5*np.arctan2(sn,cs)
    imdir=np.column_stack((np.cos(angle),np.sin(angle)))
    bdir=imdir@v["MI"][:,:2].T
    world=bdir[:,0,None]*v["sx"]*v["right"]-bdir[:,1,None]*v["sy"]*v["up"]
    world-=N*np.sum(world*N,axis=1)[:,None]
    world/=np.maximum(1e-9,np.linalg.norm(world,axis=1,keepdims=True))
    # Orientation reliability from source contrast coherence.
    gray=rgb@np.array([.299,.587,.114])
    gy,gx=np.gradient(gray);jxx=ndi.gaussian_filter(gx*gx,3);jyy=ndi.gaussian_filter(gy*gy,3);jxy=ndi.gaussian_filter(gx*gy,3)
    coherence=np.sqrt((jxx-jyy)**2+4*jxy*jxy)/np.maximum(1e-7,jxx+jyy)
    coh=sample(coherence.astype(np.float32),xy)
    w=good*np.clip(nd,0,1)**1.4*confidence*np.clip(coh,.10,1)
    tensor+=w[:,None,None]*world[:,:,None]*world[:,None,:]
    weight+=w
    cw=good*np.clip(nd,0,1)**1.4*confidence
    if n=="front":cw*=1.35
    color_sum+=cw[:,None]*cc;color_weight+=cw
    blue=(cc[:,2]>cc[:,0]+.045)&(cc[:,2]>cc[:,1]+.025)&(cc[:,2]<.75)
    # Accessory colour evidence, not semantic certainty.
    aw=cw*(1.8 if n=="back" else 1.)
    blue_score+=aw*blue;blue_weight+=aw
# Normalize and extract dominant orientation of the combined tangent field.
eigen,T=np.linalg.eigh(tensor);T=T[:,:,-1]
coh3=(eigen[:,-1]-eigen[:,-2])/np.maximum(eigen[:,-1],1e-8)
C=np.clip(color_sum/np.maximum(color_weight[:,None],1e-8),0,1)
accessory=(blue_score/np.maximum(blue_weight,1e-8)>.55)&(view_count>=1)
# A rear loop distant from scalp with only one uncertain view is not a
# valid hair guide. Preserve distant accessory only with direct depth.
valid=(weight>.005)&(coh3>.055)&~front_bad&(skin_sign>.0005*H)&(view_count>=1)
valid&=((skin_dist<.085*H)&(depth_count>=1)|(view_count>=2)&(skin_dist<.18*H)|(rear_observed&(skin_dist<.17*H))|(top_observed&(skin_dist<.085*H))|(accessory&(depth_count>=1)&(skin_dist<.27*H)))
# Eliminate isolated guide components with no plausible connection to
# the bulk. Use actual geometric connected components rather than
# removing all posterior stand-off indiscriminately.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ed=np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
graph=coo_matrix((np.ones(len(ed),dtype=np.uint8),(ed[:,0],ed[:,1])),shape=(len(verts),len(verts))).tocsr()
_,cl=connected_components(graph,directed=False)
component=cl[faces[pick,0]]
size=np.bincount(component,weights=area[pick]*0+1)
strong_component=np.bincount(component,weights=(rear_observed|top_observed|(view_count>=2)).astype(float),minlength=len(size))
valid&=(size[component]>=max(22,count*.00035))|((size[component]>=10)&(strong_component[component]>=.65*size[component]))
A["rear_observed_before_filter"]=int(rear_observed.sum())
A["rear_observed_after_filter"]=int((rear_observed&valid).sum())
A["guide_sample_count"]=int(count);A["accepted_guide_samples"]=int(valid.sum())
A["rejected_guide_samples"]=int((~valid).sum());A["accepted_accessory_samples"]=int((valid&accessory).sum())
assert valid.sum()>500,"insufficient image-supported groom samples"
P=P[valid];N=N[valid];T=T[valid];C=C[valid];accessory=accessory[valid];skin_dist=skin_dist[valid];view_count=view_count[valid];depth_count=depth_count[valid];coh3=coh3[valid];weight=weight[valid]
rear_observed=rear_observed[valid];top_observed=top_observed[valid];seen_by={n:x[valid] for n,x in seen_by.items()};seen_pixel={n:x[valid] for n,x in seen_pixel.items()}
K=cKDTree(P)
# Smooth the UNSIGNED direction by averaging orientation tensors locally.
# This reduces inconsistent image directions without inventing fixed
# radial scalp strips. No full-head cap is generated.
dd,ii=K.query(P,k=min(12,len(P)))
w=np.exp(-(dd/(.014*H))**2)*(np.sum(N[:,None,:]*N[ii],axis=2)>.30)*(accessory[:,None]==accessory[ii])
local=np.einsum("nk,nki,nkj->nij",w,T[ii],T[ii])
_,ev=np.linalg.eigh(local);T=ev[:,:,-1]
T-=N*np.sum(T*N,axis=1)[:,None];T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9)
# Trace a streamline on observed guide samples. Reject sharp jumps,
# normal flips, unsupported extrapolation, and self-returning paths.
stride=.0055*H
def trace(seed,sign):
    path=[seed];p=P[seed].copy();direction=T[seed]*sign
    for _ in range(100):
        target=p+direction*stride
        ds,js=K.query(target,k=min(16,len(P)))
        cand=[]
        for d,j in zip(np.atleast_1d(ds),np.atleast_1d(js)):
            j=int(j)
            if j in path or accessory[j]!=accessory[seed] or d>.013*H:continue
            dv=P[j]-p;ln=np.linalg.norm(dv)
            if ln<stride*.30 or ln>stride*2.5:continue
            forward=float(dv@direction/ln)
            if forward<.38 or N[j]@N[path[-1]]<.20:continue
            tt=T[j]*np.sign(T[j]@direction or 1.)
            if tt@direction<.12:continue
            if len(path)>7 and np.min(np.linalg.norm(P[path[:-5]]-P[j],axis=1))<stride*.9:continue
            cost=float(d/stride+.65*(1-forward)+.35*(1-tt@direction))
            cand.append((cost,j,tt))
        if not cand:break
        _,j,tt=min(cand,key=lambda x:x[0]);path.append(j);p=P[j]
        direction=.58*direction+.42*tt;direction/=max(1e-9,np.linalg.norm(direction))
    return path
def fitline(ix):
    pts=P[ix];length=float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
    if len(pts)<6 or length<.026*H:return None
    # Real cubic B-spline centerline, with controlled approximation
    # error. Refit tighter if smoothing crosses the measured support.
    for tol in (.0045,.0025,.0015):
        try:
            spl,_=splprep(pts.T,s=len(pts)*(tol*H)**2,k=3)
            t=np.linspace(0,1,int(np.clip(length/(.0050*H),10,80)))
            path=np.array(splev(t,spl)).T
            ds,j=K.query(path)
            if np.quantile(ds,.90)<.010*H and np.max(ds)<.018*H and np.mean(accessory[j]==accessory[ix[0]])>.95:
                return path,j,spl,length
        except (ValueError,TypeError):continue
    return None
# One representative anchor and many independent, tapered ribbons/locks.
# Width is bounded by local support, not a fixed helmet patch grid.
covered=np.zeros(len(P),bool);hair=[];curves=[];regions={}
center=np.median(head,axis=0);zmin=float(head[:,2].min())
mat=bpy.data.materials.new("P476 source hair color");mat.use_nodes=True
bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.44
node=mat.node_tree.nodes.new("ShaderNodeVertexColor");node.layer_name="HairColor";mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
amat=bpy.data.materials.new("P476 source accessory color");amat.use_nodes=True
ab=amat.node_tree.nodes.get("Principled BSDF");ab.inputs["Roughness"].default_value=.58
an=amat.node_tree.nodes.new("ShaderNodeVertexColor");an.layer_name="HairColor";amat.node_tree.links.new(an.outputs["Color"],ab.inputs["Base Color"])
def label(p,isacc):
    if isacc:return "accessory"
    x,y,z=p-center
    side="L" if x<0 else "R"
    if y<-.055*H and z>-.035*H:return "front_"+side
    if y<-.02*H and z<-.035*H:return "face_framing_"+side
    if y>.04*H and p[2]<zmin+.44*H:return "nape_"+side
    if y>.055*H:return "rear_"+side
    return "side_"+side
def sweep(path,ix,halfwidth,region):
    v=[];f=[];colors=[];R=8
    isacc=region=="accessory"
    source=C[ix]
    source=ndi.gaussian_filter1d(source,2.1,axis=0,mode="nearest")
    # Measured colors, with limited cross-section shading. No rock-like
    # geometric surface noise added and no source background sampled.
    for i,p in enumerate(path):
        t=i/(len(path)-1);axis=path[min(i+1,len(path)-1)]-path[max(0,i-1)]
        axis/=max(1e-9,np.linalg.norm(axis))
        normal=N[ix[i]]-axis*(N[ix[i]]@axis)
        if np.linalg.norm(normal)<1e-5:return None
        normal/=np.linalg.norm(normal);lateral=np.cross(axis,normal)
        # Near the two ends taper, but keep the body of each lock broad.
        taper=.48+.52*min(1.,t/.10,(1-t)/.14)
        w=halfwidth*taper;thick=w*(.22 if isacc else .25)
        for k in range(R):
            a=2*np.pi*k/R
            q=p+lateral*w*np.cos(a)+normal*thick*np.sin(a)
            hit,no,_,_=tree.find_nearest(Vector(q))
            if hit is not None:
                clearance=float((Vector(q)-hit).dot(no))
                if clearance<.0015*H:
                    q=q+np.array(no)*(.0015*H-clearance)
            v.append(tuple(q));colors.append(np.clip(source[i]*(.94+.06*np.sin(a)),0,1))
    for i in range(len(path)-1):
        for k in range(R):
            f.append((i*R+k,i*R+(k+1)%R,(i+1)*R+(k+1)%R,(i+1)*R+k))
    f.extend([tuple(reversed(range(R))),tuple((len(path)-1)*R+k for k in range(R))])
    me=bpy.data.meshes.new("SplineLock_"+region);me.from_pydata(v,[],f);me.update()
    obj=bpy.data.objects.new("P476_lock_%s_%03d"%(region,len(hair)),me);scene.collection.objects.link(obj)
    # Consistent face normals and smooth surfaces.
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    me.materials.append(amat if isacc else mat)
    ca=me.color_attributes.new(name="HairColor",type="FLOAT_COLOR",domain="POINT")
    c=np.asarray(colors);lin=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    ca.data.foreach_set("color",np.column_stack((lin,np.ones(len(c)))).astype(np.float32).ravel())
    for face in me.polygons:face.use_smooth=True
    obj["hair_region_inferred"]=region;obj["spline_degree"]=3
    return obj

# Allocate the generation budget by region AND actual uncovered source
# rays. The previous globally sorted 420 locks starved the rear view.
# Keep a bounded budget, but don't stop simply because a fixed count
# is reached if coverage remains poor.
priority=coh3+.18*view_count+.20*depth_count+np.minimum(weight,1)*.20
labels=np.array([label(p,bool(a)) for p,a in zip(P,accessory)])
unique=np.unique(labels)
bins={n:np.flatnonzero(labels==n) for n in unique}
failed=np.zeros(len(P),bool)
pixel_covered={n:np.zeros(65536,bool) for n in seen_by}
target_pixels={}
for n,v in allviews.items():
    yy,xx=np.mgrid[:256,:256]
    target_pixels[n]=sample(v["hm"].astype(np.float32),np.column_stack((xx.ravel()*2+.5,yy.ravel()*2+.5)))>.5
def mark(near):
    covered[near]=True
    for n in seen_by:
        jj=near[seen_by[n][near]]
        pixel_covered[n][seen_pixel[n][jj]]=True
def pixel_metrics():
    return {n:float((pixel_covered[n]&target_pixels[n]).sum()/max(1,target_pixels[n].sum())) for n in seen_by}
A["coverage_rounds"]=[]
def try_seed(seed):
    if covered[seed] or failed[seed]:return False
    left=trace(int(seed),-1);right=trace(int(seed),1);ix=left[:0:-1]+right
    if len(ix)<6:failed[seed]=True;return False
    result=fitline(ix)
    if result is None:failed[seed]=True;return False
    path,j,spl,length=result
    straight=np.linalg.norm(path[-1]-path[0])
    if straight<.16*length or (not accessory[seed] and np.mean((skin_dist[j]>.085*H)&(view_count[j]<2)&~rear_observed[j])>.30):
        failed[seed]=True;return False
    region=label(np.median(path,axis=0),bool(accessory[seed]))
    # Wider overlapping, flat locks in the rear; narrow face-framing
    # locks. Do not approximate coverage with seed count alone.
    radius=(.018 if region.startswith(("rear","nape")) else .014 if region.startswith("side") else .0115)*H
    if accessory[seed]:radius=.014*H
    neighbors=K.query_ball_point(path,r=radius*1.3)
    density=np.median([len(x) for x in neighbors])
    radius*=float(np.clip(math.sqrt(max(density,1)/18),.65,1.45))
    near=K.query_ball_point(path,r=radius*.88)
    near=np.unique(np.concatenate([np.asarray(x,dtype=int) for x in near]))
    near=near[accessory[near]==accessory[seed]]
    if len(near)<7 or np.mean(~covered[near])<.10:
        failed[seed]=True;return False
    obj=sweep(path,j,radius,region)
    if obj is None:failed[seed]=True;return False
    hair.append(obj);mark(near);regions[region]=regions.get(region,0)+1
    knots,coeff,degree=spl
    curves.append({"object":obj.name,"region_inferred":region,"knots":np.asarray(knots).tolist(),"control_points":np.array(coeff).T.tolist(),"degree":int(degree),"halfwidth":float(radius),"length":length})
    return True
# Regional round robin: prioritize the most uncovered observations.
# Regional quotas prevent one high-confidence view from consuming all
# geometry. Candidate priorities are recomputed after each small batch.
for rnd in range(18):
    made=0
    for n in sorted(bins,key=lambda n:float(covered[bins[n]].mean())):
        jj=bins[n]
        cand=jj[~covered[jj]&~failed[jj]]
        if not len(cand):continue
        scores=priority[cand].copy()
        for view in seen_by:
            missing=target_pixels[view]&~pixel_covered[view]
            scores+=seen_by[view][cand]*missing[seen_pixel[view][cand]]*(1.8 if view=="back" else .9)
        order=cand[np.argsort(-scores)]
        added=0
        for seed in order:
            if len(hair)>=850 or added>=12:break
            if try_seed(seed):added+=1;made+=1
        if len(hair)>=850:break
    A["coverage_rounds"].append({"round":rnd+1,"added":made,"locks":len(hair),"guide_sample_coverage":float(covered.mean()),"source_ray_coverage_proxy":pixel_metrics(),"regions":{n:float(covered[bins[n]].mean()) for n in bins}})
    print("COVERAGE_ROUND",A["coverage_rounds"][-1],flush=True)
    if not made or len(hair)>=850 or (covered.mean()>=.94 and min(float(covered[x].mean()) for x in bins.values() if len(x)>=30)>=.88):break
A["source_ray_coverage_proxy"]=pixel_metrics()
A["region_coverage"]={n:float(covered[x].mean()) for n,x in bins.items()}
# This is an approximate ray coverage of sampled guide points, not the
# actual final rendered silhouette metric calculated below.
assert len(hair)>10,"insufficient independent spline locks"
A["spline_lock_count"]=len(hair);A["inferred_region_counts"]=regions;A["guide_sample_coverage"]=float(covered.mean())
A["uncovered_guide_samples"]=int((~covered).sum());A["rejected_trace_seeds"]=int(failed.sum())
A["explicit_cubic_centerlines"]=True;A["semantic_braid_recovered"]=False
(O/"spline_controls.json").write_text(json.dumps(curves,separators=(",",":")))
save()
# Evaluate actual visible hair silhouette, with head occlusion, in every
# accepted input view. Both a geometric candidate and failure audit remain.
hv=[];hf=[]
for o in hair:
    off=len(hv);hv.extend([o.matrix_world@v.co for v in o.data.vertices]);hf.extend([tuple(off+i for i in f.vertices) for f in o.data.polygons])
htree=BVHTree.FromPolygons(hv,hf)
for n,v in allviews.items():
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
A["quality_pass"]=bool(len(allviews)==5 and all(r["visible_hair_iou"]>=.90 for r in A["quality_views"].values()))
A["front_extra_fraction"]=float(A["quality_views"]["front"]["extra_pixels"]/max(1,A["quality_views"]["front"]["target_pixels"]))
A["quality_pass"]=bool(A["quality_pass"] and A["front_extra_fraction"]<=.05 and A["guide_sample_coverage"]>=.90 and not A["whole_head_shell_exported"])
A["coverage_proxy_note"]="guide sample/ray coverage is not final rendered coverage; final quality_views is authoritative"
A["roughness_metric_note"]="guide-only voxel metric; not final strand quality"
A["limitations"]=["Relative depth not a calibrated scan; source view inconsistency can block reconstruction","Top uses fitted elevation and validated depth or silhouette-only evidence; bottom diagnostic","Independent cubic spline locks are inferred from image orientation, not verified root-to-tip identities or braid topology; accessory colour separation is approximate; no rig/dynamics","Vertex colour only; not a baked hair fiber texture","Silhouette score is not photorealism or collision certification"]
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P476_assembled_depth_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["completed"]=True;save()
if not A["quality_pass"]:raise RuntimeError("Review geometry exported, but source silhouette quality gate failed.")
