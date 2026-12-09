"""P490 common scalp-space groom experiment in Blender.
Ten-view masks/rail candidates provide soft directional evidence; generated
reference views are not calibrated. Native Blender Curve guides with bevel
splines, evaluated to mesh for GLB. Not Geometry Nodes Hair Curves.
"""
import os,json,math,base64,zlib
from pathlib import Path
import bpy,numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
O=Path(os.environ["GROOM_OUT"]).resolve();O.mkdir(parents=True,exist_ok=True)
D=json.loads(zlib.decompress(base64.b64decode(Path(os.environ["GROOM_TEN"]).read_text())))
assert D["schema"]=="p489-ten-view-boundary-review-v1"
A={"revision":"P490","review_only":True,"releaseApproved":False,"quality_pass":False,"geometry_generated":False,"completed":False,"limitations":["Native Blender legacy Curve splines, not Geometry Nodes Hair Curves","Camera fit and reversed right profile are estimated from labels and image review","Same physical lock correspondence not verified; common scalp flow uses pooled local observations","Native panel width about 210 px; source RGB not supplied in this stage; colors approximate","No animation or hair physics"]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"]
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
tree=BVHTree.FromPolygons([Vector(p) for p in head.tolist()],[tuple(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
lo=head.min(0);hi=head.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)*.5;GC=np.array([C[0],C[1],lo[2]+.69*H])
def unit(p):return p/max(np.linalg.norm(p),1e-10)
# Smooth continuous scalp proxy derived from the actual restored head.
nt,na=100,160;rad=np.zeros((nt,na))
for j,theta in enumerate(np.linspace(0,np.pi,nt)):
    for k,az in enumerate(np.arange(na)*2*np.pi/na):
        d=np.array([np.sin(theta)*np.cos(az),np.sin(theta)*np.sin(az),np.cos(theta)])
        hit,_,_,_=tree.ray_cast(Vector(GC+d*2*H),Vector(-d),4*H)
        rad[j,k]=max(.04*H,float((np.asarray(hit)-GC)@d)) if hit is not None else .13*H
rad=ndi.gaussian_filter(rad,(2.0,2.0),mode=("nearest","wrap"))
def surf(d,lift=0.):
    d=unit(d);t=np.arccos(np.clip(d[2],-1,1));a=np.arctan2(d[1],d[0])%(2*np.pi)
    r=float(ndi.map_coordinates(rad,[[t/np.pi*(nt-1)],[a/(2*np.pi)*na]],order=1,mode="grid-wrap")[0])
    return GC+d*(r+lift*H)
def sdf(m):return ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)
def decode(m,key):
    w,h=m["size"];return np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(m[key])),np.uint8))[:w*h].reshape(h,w).astype(bool)
names=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
views={}
# Head upper scalp dimensions define common world scale. Fit each panel
# independently for estimated camera translation/scale, excluding tails.
skull=head[head[:,2]>lo[2]+.57*H]
for k,n in enumerate(names):
    m=decode(D["masks"][n],"hair_mask_zlib_b64");acc=decode(D["masks"][n],"accessory_mask_zlib_b64")
    h,w=m.shape;flip=n=="right"
    if flip:m=m[:,::-1].copy();acc=acc[:,::-1].copy()
    yy,xx=np.where(m);assert len(xx)>100
    if k<8:
        a=k*np.pi/4;d=np.array([-np.sin(a),-np.cos(a),0.]);r=np.array([np.cos(a),-np.sin(a),0.]);u=np.array([0.,0.,1.])
    else:
        d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
    upper=m.copy()
    if k<8:upper[int(np.quantile(yy,.70)):]=False
    y2,x2=np.where(upper)
    px=skull@r;span=float(np.quantile(px,.995)-np.quantile(px,.005))
    sc=span*1.14/max(1,np.quantile(x2,.99)-np.quantile(x2,.01))
    cx=float((np.quantile(x2,.01)+np.quantile(x2,.99))*.5)
    rc=float((np.quantile(px,.005)+np.quantile(px,.995))*.5)
    if k<8:
        cy=float(np.quantile(yy,.015));uc=float(hi[2]+.030*H)
        sy=sc
    else:
        pu=skull@u;cy=float((np.quantile(yy,.01)+np.quantile(yy,.99))*.5);uc=float((pu.max()+pu.min())*.5)
        sy=float((pu.max()-pu.min())*1.18/max(1,np.quantile(yy,.99)-np.quantile(yy,.01)))
    views[n]={"d":d,"r":r,"u":u,"sc":sc,"sy":sy,"cx":cx,"cy":cy,"rc":rc,"uc":uc,"m":m,"acc":acc,"sdf":sdf(m),"flip":flip}
A["views"]={n:{"native_size":list(v["m"].shape[::-1]),"mirrored":v["flip"],"world_per_pixel":[v["sc"],v["sy"]],"camera_calibrated":False} for n,v in views.items()}
def project(v,p):
    p=np.atleast_2d(p)
    return np.column_stack(((p@v["r"]-v["rc"])/v["sc"]+v["cx"],v["cy"]+(v["uc"]-p@v["u"])/v["sy"]))
def ray(v,xy):
    r=v["rc"]+(xy[0]-v["cx"])*v["sc"];u=v["uc"]-(xy[1]-v["cy"])*v["sy"]
    return Vector(r*v["r"]+u*v["u"]+v["d"]*(float(GC@v["d"])+2*H)),Vector(-v["d"])
def sample(im,xy):return ndi.map_coordinates(im,[xy[:,1],xy[:,0]],order=1,mode="constant",cval=-100)
def hit(v,xy):
    p,d=ray(v,xy);q,_,_,_=tree.ray_cast(p,d,4*H)
    return None if q is None else np.asarray(q)
def scalp_support(p):
    p=np.atleast_2d(p);normal=p-GC;normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    total=np.zeros(len(p));weights=np.zeros(len(p));neg=np.zeros(len(p))
    for name,v in views.items():
        if name=="bottom":continue
        facing=np.clip((normal@v["d"]-.12)/.65,0,1)
        s=sample(v["sdf"],project(v,p))
        total+=facing*np.clip(s/5.,-2.,1.);weights+=facing
        if name=="front":neg=np.maximum(neg,np.where(facing>.4,np.maximum(0,-s-2),0))
    return total/np.maximum(weights,1e-8)-.12*neg
# Lift candidate centers onto the SAME skull, never independent volumes.
# Only nearby supported samples contribute to the common tangent field.
tracks=[];evidence=[];A["candidate_tracks"]=[]
for tr in D["tracks"]:
    n=tr["view"];v=views[n];N=tr["station_count"];g=tr["semantic_group"]
    co=np.frombuffer(zlib.decompress(base64.b64decode(tr["coordinates_i16_halfpx_zlib_b64"])),dtype="<i2").reshape(N,3,2).astype(float)*.5
    ok=np.unpackbits(np.frombuffer(base64.b64decode(tr["confidence_bits_b64"]),np.uint8))[:N].astype(bool)
    if v["flip"]:co[:,:,0]=v["m"].shape[1]-1-co[:,:,0]
    # Middle column is centre; both edges contribute a width estimate.
    xy=co[:,1,:];w=np.linalg.norm(co[:,2]-co[:,0],axis=1)*v["sc"]*.5
    # Candidate confidence includes source foreground membership.
    ok&=sample(v["sdf"],xy)>0
    xyz=np.full((N,3),np.nan)
    for i in range(N):
        if not ok[i]:continue
        p=hit(v,xy[i])
        if p is not None:xyz[i]=surf(p-GC,.010 if g not in ("braid","bun") else .026)
    good=np.isfinite(xyz).all(1)
    A["candidate_tracks"].append({"id":tr["id"],"view":n,"group":g,"supported_2d":int(ok.sum()),"scalp_hits":int(good.sum())})
    tracks.append((tr["id"],n,g,xy,w,ok,xyz))
    if g not in ("fringe","sweep","crown","inner_sweep") or good.sum()<24:continue
    ids=np.flatnonzero(good)
    for i in ids[1:-1]:
        if not(good[i-1] and good[i+1]):continue
        p=xyz[i];t=unit(xyz[i+1]-xyz[i-1]);normal=unit(p-GC);t=unit(t-normal*np.dot(t,normal))
        if np.linalg.norm(t)<.5:continue
        evidence.append((p,t,float(np.clip(w[i]/H,.005,.034)),n))
assert len(evidence)>100,"insufficient shared scalp observations"
P=np.array([e[0] for e in evidence]);T=np.array([e[1] for e in evidence]);WW=np.array([e[2] for e in evidence]);VN=np.array([e[3] for e in evidence])
kd=cKDTree(P)
A["scalp_flow_observations"]=len(P)
def flow(p,prev=None):
    dist,idx=kd.query(p,k=min(28,len(P)));normal=unit(p-GC)
    if dist[0]>.11*H:return None,0,0
    # Weight each image rather than allowing dense stations in one
    # image to dominate the common field. Tangents are unoriented lines.
    w=np.exp(-(dist/(.045*H))**2)
    for n in set(VN[idx]):
        mask=VN[idx]==n;w[mask]/=max(1,mask.sum())
    if w.sum()<1e-8:return None,0,0
    t=T[idx];M=(t*w[:,None]).T@t
    _,vec=np.linalg.eigh(M);d=vec[:,-1];d=unit(d-normal*np.dot(d,normal))
    if prev is not None and d@prev<0:d=-d
    width=float(np.average(WW[idx],weights=w))
    return d,width,len(set(VN[idx][dist<.075*H]))
# Sample scalp in a regular angular grid; use long, shared-flow guides,
# not disconnected fragments. All paths are in one world-space field.
cand=[]
for theta in np.linspace(.055,2.08,38):
    for az in np.arange(max(8,int(92*np.sin(theta))))*2*np.pi/max(8,int(92*np.sin(theta))):
        d=np.array([np.sin(theta)*np.cos(az),np.sin(theta)*np.sin(az),np.cos(theta)])
        p=surf(d,.011);cand.append(p)
cand=np.array(cand);sup=scalp_support(cand);dist,_=kd.query(cand)
cand=cand[(sup>.10)&(dist<.075*H)]
rng=np.random.default_rng(490);rng.shuffle(cand)
def trace(p,sgn):
    out=[p];prev=None
    for step in range(90):
        t,w,n=flow(out[-1],prev)
        if t is None:break
        if prev is None:t*=sgn
        if prev is not None and t@prev<.45:break
        q=surf(out[-1]+t*.005*H-GC,.010)
        if scalp_support(q)[0]<-.12:break
        if np.linalg.norm(q-out[-1])<.0015*H:break
        if len(out)>9 and np.min(np.linalg.norm(np.array(out[:-7])-q,axis=1))<.008*H:break
        prev=unit(q-out[-1]);out.append(q)
    return out
guides=[];used=[]
for p in cand:
    if len(guides)>=170:break
    if used and min(np.linalg.norm(np.asarray(used)-p,axis=1))<.012*H:continue
    a=trace(p,-1);b=trace(p,1);q=np.asarray(a[:0:-1]+b)
    if len(q)<18:continue
    q=ndi.gaussian_filter1d(q,3.,axis=0,mode="nearest")
    q=np.array([surf(x-GC,.010) for x in q])
    if np.linalg.norm(np.diff(q,axis=0),axis=1).sum()<.075*H:continue
    # Orient visible anterior roots towards the posterior; no claim
    # that this is the original strand's exact root.
    if q[0,1]>q[-1,1]:q=q[::-1]
    w=np.array([np.clip(flow(x)[1],.008,.019)*H for x in q])
    w=ndi.gaussian_filter1d(w,4.)
    guides.append((q,w,"scalp_flow"));used.extend(q[::2].tolist())
A["scalp_guides"]=len(guides)
# Material with small strand-group color variation, not copied baked
# lighting from a single projection. Approximate silver palette.
mats=[]
for i,k in enumerate(np.linspace(.75,1.20,7)):
    m=bpy.data.materials.new("P490_silver_%d"%i);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    rgb=np.clip(np.array([.34,.30,.28])*k,0,1);bs.inputs["Base Color"].default_value=(*rgb,1);bs.inputs["Roughness"].default_value=.42
    m.diffuse_color=(*rgb,1);mats.append(m)
def add_curve(name,paths,radii,region):
    cu=bpy.data.curves.new(name,"CURVE");cu.dimensions="3D";cu.resolution_u=2;cu.bevel_resolution=2
    cu.bevel_depth=.003*H;cu.use_fill_caps=True
    for m in mats:cu.materials.append(m)
    for j,(p,w) in enumerate(zip(paths,radii)):
        sp=cu.splines.new("POLY");sp.points.add(len(p)-1);sp.material_index=(j+len(name))%len(mats)
        for pt,x,rr in zip(sp.points,p,w):
            pt.co=(*x,1);pt.radius=float(max(.00018*H,rr)/cu.bevel_depth)
    ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob["groom_region"]=region
    return ob
curveobjs=[]
def bundle(name,p,w,region,n=7):
    p=np.asarray(p);w=np.asarray(w)
    # Parallel-transport-like continuous normal frame. No independent
    # left/right depth interpolation that caused P488's crumpled ribbons.
    axis=np.gradient(p,axis=0);axis/=np.maximum(1e-9,np.linalg.norm(axis,axis=1,keepdims=True))
    normal=p-GC;normal-=axis*np.sum(normal*axis,axis=1)[:,None];normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    for i in range(1,len(normal)):
        if normal[i]@normal[i-1]<0:normal[i]*=-1
    lat=np.cross(axis,normal);lat/=np.maximum(1e-9,np.linalg.norm(lat,axis=1,keepdims=True))
    t=np.linspace(0,1,len(p));taper=.20+.80*np.minimum(1,np.minimum(t/.08,(1-t)/.20))
    paths=[];radii=[]
    for j in range(n):
        a=2*j/max(1,n-1)-1
        phase=float(rng.uniform(0,2*np.pi))
        off=w*(.82*a+.028*np.sin(t*2*np.pi+phase))*taper
        height=w*(.24*np.sqrt(max(0,1-a*a))+.035*np.sin(t*2*np.pi+phase))
        path=p+lat*off[:,None]+normal*height[:,None]
        rr=np.maximum(.00025*H,w*(1.14/n)*taper)
        paths.append(path);radii.append(rr)
    curveobjs.append(add_curve(name,paths,radii,region))
for i,(q,w,rg) in enumerate(guides):bundle("P490_flow_%03d"%i,q,w,rg,7)
# Shared braid backbone inferred from measured braid tracks projected
# into a posterior angular coordinate. This is a single route, not
# independent front/side/back braid meshes.
braid=[]
for tid,n,g,xy,w,ok,xyz in tracks:
    if g!="braid" or n in ("top","bottom"):continue
    for p in xyz[np.isfinite(xyz).all(1)]:
        d=unit(p-GC);a=math.atan2(d[0],d[1])
        if abs(a)<1.8 and p[2]>lo[2]+.36*H:braid.append((a,math.asin(np.clip(d[2],-1,1))))
if len(braid)>40:
    arr=np.array(braid);angs=np.linspace(max(-1.55,np.quantile(arr[:,0],.03)),min(1.55,np.quantile(arr[:,0],.97)),128)
    el=[]
    for a in angs:
        d=np.abs(arr[:,0]-a);ix=np.argsort(d)[:max(8,min(40,len(arr)//8))]
        el.append(np.average(arr[ix,1],weights=np.exp(-(d[ix]/.18)**2)+1e-6))
    el=ndi.gaussian_filter1d(el,6.);ctr=np.array([surf([np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)],.027) for a,e in zip(angs,el)])
    axis=np.gradient(ctr,axis=0);axis/=np.maximum(np.linalg.norm(axis,axis=1,keepdims=True),1e-9)
    normal=ctr-GC;normal-=axis*np.sum(normal*axis,axis=1)[:,None];normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-9);lat=np.cross(axis,normal)
    t=np.linspace(0,1,len(ctr));amp=.016*H
    for j in range(3):
        phase=2*np.pi*(3.5*t+j/3)
        p=ctr+lat*(amp*np.sin(phase))[:,None]+normal*(amp*np.cos(phase))[:,None]
        bundle("P490_braid_%d"%j,p,np.full(len(p),.014*H),"braid",8)
    A["braid_backbone_observations"]=len(braid)
# Tendrils from front measured paths, supported depth estimated using
# scalp at the root and smoothly extended near the cheek, not a pole.
v=views["front"]
for tid,n,g,xy,w,ok,xyz in tracks:
    if n!="front" or g!="tendril":continue
    ids=np.flatnonzero(ok)
    if len(ids)<25:continue
    t=np.linspace(0,1,90);q=np.column_stack([np.interp(t,np.linspace(0,1,len(xy)),xy[:,k]) for k in range(2)])
    q=ndi.gaussian_filter1d(q,3.,axis=0,mode="nearest")
    dep=[]
    for pos in q:
        p=hit(v,pos)
        dep.append(float(p@v["d"]) if p is not None else np.nan)
    dep=np.array(dep);good=np.isfinite(dep)
    if good.sum()<5:continue
    dep=np.interp(np.arange(len(dep)),np.flatnonzero(good),dep[good])
    dep=ndi.gaussian_filter1d(dep,5.)+.012*H
    p=(v["rc"]+(q[:,0]-v["cx"])*v["sc"])[:,None]*v["r"]+(v["uc"]-(q[:,1]-v["cy"])*v["sy"])[:,None]*v["u"]+dep[:,None]*v["d"]
    r=np.interp(t,np.linspace(0,1,len(w)),w);r=np.clip(ndi.gaussian_filter1d(r,3.),.001*H,.012*H)
    bundle("P490_"+tid,p,r,"tendril",6)
# Rear bun observations guide a shared compact knot envelope. No
# isolated ring; neighboring loops follow a scalp-supported gather.
bun=[]
for tid,n,g,xy,w,ok,xyz in tracks:
    if g=="bun":bun.extend(xyz[np.isfinite(xyz).all(1)].tolist())
if len(bun)>20:
    p=np.array(bun);p=p[p[:,1]>GC[1]]
    if len(p)>20:
        anchor=np.median(p,axis=0);anchor=surf(anchor-GC,.040)
        for j in range(12):
            t=np.linspace(0,1,72);a=2*np.pi*j/12+np.pi*1.15*t
            # Smooth radial knot; converge at the measured rear location.
            r=(.025+.060*np.sin(np.pi*t))*H
            q=anchor+np.column_stack((r*np.cos(a),(.014+.025*np.sin(np.pi*t))*H,.70*r*np.sin(a)))
            bundle("P490_bun_%02d"%j,q,np.full(len(t),.010*H),"bun",6)
        A["bun_anchor"]=anchor.tolist()
# Save native editable curve model before mesh conversion. Preserve
# independent groups for future rigging; no physics claim.
assert curveobjs,"no groom curves"
A["native_curve_objects"]=len(curveobjs);A["native_splines"]=sum(len(o.data.splines) for o in curveobjs)
A["geometry_generated"]=True;save()
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P490_groom_review.blend"))
# Convert evaluated curves to meshes for standard glTF (curve data is
# retained in the saved BLEND). Keep each semantic curve group distinct.
hair=[];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for ob in curveobjs:
    ev=ob.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    out=bpy.data.objects.new(ob.name+"_mesh",me);scene.collection.objects.link(out)
    out.matrix_world=ob.matrix_world.copy();out["groom_region"]=ob["groom_region"]
    for f in me.polygons:f.use_smooth=True
    hair.append(out)
# Accessory is deliberately not fabricated in this hair-flow test.
A["accessory_generated"]=False
hv=[];hf=[]
for ob in hair:
    off=len(hv);hv.extend([ob.matrix_world@v.co for v in ob.data.vertices]);hf.extend([tuple(off+int(i) for i in f.vertices) for f in ob.data.polygons])
assert hv and hf
ht=BVHTree.FromPolygons(hv,hf)
A["quality_views"]={}
for n,v in views.items():
    target=v["m"];h,w=target.shape;pred=np.zeros_like(target);alone=np.zeros_like(target);skinvis=np.zeros_like(target)
    for y in range(h):
        for x in range(w):
            p,d=ray(v,(x,y));hit,_,_,dh=ht.ray_cast(p,d,4*H)
            sh,_,_,ds=tree.ray_cast(p,d,4*H)
            alone[y,x]=hit is not None
            pred[y,x]=hit is not None and (sh is None or dh<ds)
            skinvis[y,x]=sh is not None and (hit is None or dh>=ds)
    def iou(q):return float((q&target).sum()/max(1,(q|target).sum()))
    A["quality_views"][n]={"hair_only_iou":iou(alone),"assembled_iou":iou(pred),"exposed_skin_px":int((skinvis&target).sum()),"target_px":int(target.sum()),"camera_calibrated":False}
    pic=np.zeros((h,w,3),np.uint8)+35;pic[target&pred]=[170,170,170];pic[target&~pred]=[232,65,55];pic[pred&~target]=[55,145,235]
    Image.fromarray(pic).save(O/(n+"_fit.png"));print("P490_FIT",n,A["quality_views"][n],flush=True);save()
bpy.ops.object.select_all(action="DESELECT")
for ob in faceparts+hair:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
bpy.ops.export_scene.gltf(filepath=str(O/"P490_assembled_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["completed"]=True;A["mesh_groups"]=len(hair);A["verified_same_lock_correspondence"]=False;A["quality_pass"]=False;save()
print("P490_REVIEW_COMPLETE",len(hair),flush=True)
raise RuntimeError("Review GLB exported; source calibration and physical lock identity not verified.")
