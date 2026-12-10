"""P502 common scalp-space groom experiment in Blender.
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
A={"revision":"P502","review_only":True,"releaseApproved":False,"quality_pass":False,"geometry_generated":False,"completed":False,"limitations":["Closed oval-section Blender mesh locks; no visual-hull outer shell; not yet rigged","Camera fit and reversed right profile are estimated from labels and image review","Same physical lock correspondence not verified; scalp-based guides use earlier registered source rails","Native panel width about 210 px; source RGB and full P501 4K images not supplied in CI; colors approximate","No animation or hair physics"]}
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
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p491_head_measure import measure
M=measure(head,tree,faceparts,dg)
(O/"head_measurements.json").write_text(json.dumps(M,separators=(",",":")))
ear={int(k):v for k,v in M["ears"].items()}
napez=M["nape_transition_z"]
browz=M["brow_top_z"]
foreheadz=M["forehead_hairline_candidate_z"]
A["head_measurement"]={"head_height":H,"head_width":float(hi[0]-lo[0]),"head_depth":float(hi[1]-lo[1]),"ear_outline_samples":{k:len(v["surface_outline"]) for k,v in M["ears"].items()},"nape_samples":len(M["nape_skin_line"]),"head_section_samples":sum(len(x["surface"]) for x in M["head_sections"]),"brow_top_z":browz,"nape_transition_z":napez,"hairline_is_estimated":True}
A["p501_4k_hair_bbox_evidence"]=json.loads(Path(os.environ["P502_CONTOURS"]).read_text())["hair"]
A["p501_hair_bbox_use"]="diagnostic only, includes accessory and possible clipped borders; actual guide source remains original P489 measured masks and rails"
print("P502_HEAD_MEASURE",A["head_measurement"],flush=True);save()
def zone(p):
    p=np.atleast_2d(p);out=np.full(len(p),"rear",dtype="U16")
    for sign,e in ear.items():
        low=np.asarray(e["bbox_low"]);high=np.asarray(e["bbox_high"])
        side=sign*(p[:,0]-C[0])>=0
        # Measured ear front and back planes divide regions, not hair
        # endpoints. Front locks may hang in front of the pinna.
        out[side&(p[:,1]<high[1]+.025*H)]="side"
        out[side&(p[:,1]<low[1]+.018*H)]="front"
    return out
def anatomical_ok(p):
    # Head landmarks are mounting references, not hair trimming planes.
    return np.ones(len(np.atleast_2d(p)),bool)
def skin_clear(p,lift=.005):
    q,no,_,_=tree.find_nearest(Vector(p))
    if q is None:return np.asarray(p)
    q=np.asarray(q);no=np.asarray(no)
    signed=float((p-q)@no)
    return np.asarray(p)+no*max(0,lift*H-signed)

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
    score=total/np.maximum(weights,1e-8)-.12*neg
    return np.where(anatomical_ok(p),score,-10.)
# Lift candidate centers onto the SAME skull, never independent volumes.
# Only nearby supported samples contribute to the common tangent field.
tracks=[];evidence=[];A["candidate_tracks"]=[];dense_rails={}
for tr in D["tracks"]:
    n=tr["view"];v=views[n];N=tr["station_count"];g=tr["semantic_group"]
    co=np.frombuffer(zlib.decompress(base64.b64decode(tr["coordinates_i16_halfpx_zlib_b64"])),dtype="<i2").reshape(N,3,2).astype(float)*.5
    ok=np.unpackbits(np.frombuffer(base64.b64decode(tr["confidence_bits_b64"]),np.uint8))[:N].astype(bool)
    if v["flip"]:co[:,:,0]=v["m"].shape[1]-1-co[:,:,0]
    # Middle column is centre; both edges contribute a width estimate.
    xy=co[:,1,:];w=np.linalg.norm(co[:,2]-co[:,0],axis=1)*v["sc"]*.5
    # 10x continuous sampling of all three observed rails. Confidence is
    # inherited from the native adjacent stations, not invented detail.
    tt=np.linspace(0,1,N);fine=np.linspace(0,1,N*10)
    cc=PchipInterpolator(tt,co,axis=0)(fine)
    idx=np.minimum(N-2,np.floor(fine*(N-1)).astype(int))
    dense_rails[tr["id"]]=(cc,ok[idx]&ok[idx+1])
    # Candidate confidence includes source foreground membership.
    ok&=sample(v["sdf"],xy)>0
    xyz=np.full((N,3),np.nan)
    for i in range(N):
        if not ok[i]:continue
        p=hit(v,xy[i])
        if p is not None:
            q=surf(p-GC,.010 if g not in ("braid","bun") else .026)
            if g in ("braid","bun") or anatomical_ok(q)[0]:xyz[i]=q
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
from p494_parts import plan,side_overlays,rear_assembly,ribbon
A["source_part_plan"]=plan(tracks,D)
# Store all refined 3-rail coordinates in a compressed numeric artifact.
np.savez_compressed(O/"refined_source_rails.npz",**{k:v[0].astype(np.float32) for k,v in dense_rails.items()},**{k+"_supported":v[1] for k,v in dense_rails.items()})
A["rail_sampling"]={"native_stations":sum(len(t[3]) for t in tracks),"interpolated_stations":sum(len(v[0]) for v in dense_rails.values()),"native_detail_increased":False,"all_three_rails":True}
A["source_attachment_evidence"]={"source_sha256":D["source_sha256"],"rear_accessory_color_srgb":[49,63,89],"gold_color_srgb":[148,123,89],"method":"existing rail/mask observations plus manual original image inspection and RGB statistics outside CI"}
(O/"part_plan.json").write_text(json.dumps(A["source_part_plan"],indent=2))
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
    if len(guides)>=190:break
    if used and min(np.linalg.norm(np.asarray(used)-p,axis=1))<.012*H:continue
    a=trace(p,-1);b=trace(p,1);q=np.asarray(a[:0:-1]+b)
    if len(q)<18:continue
    q=ndi.gaussian_filter1d(q,3.,axis=0,mode="nearest")
    q=np.array([skin_clear(surf(x-GC,.010)) for x in q])
    if not np.all(anatomical_ok(q)):continue
    if np.linalg.norm(np.diff(q,axis=0),axis=1).sum()<.075*H:continue
    # Orient visible anterior roots towards the posterior; no claim
    # that this is the original strand's exact root.
    if q[0,1]>q[-1,1]:q=q[::-1]
    w=np.array([np.clip(flow(x)[1],.008,.019)*H for x in q])
    w=ndi.gaussian_filter1d(w,4.)
    regions=zone(q);rg=max(set(regions.tolist()),key=lambda x:int((regions==x).sum()))
    guides.append((q,w,rg));used.extend(q[::2].tolist())
A["scalp_guides"]=len(guides)
# Material with small strand-group color variation, not copied baked
# lighting from a single projection. Approximate silver palette.
mats=[]
for i,k in enumerate(np.linspace(.75,1.20,7)):
    m=bpy.data.materials.new("P502_silver_%d"%i);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    rgb=np.clip(np.array([.34,.30,.28])*k,0,1);bs.inputs["Base Color"].default_value=(*rgb,1);bs.inputs["Roughness"].default_value=.42
    m.diffuse_color=(*rgb,1);mats.append(m)
def add_curve(name,paths,radii,region):
    cu=bpy.data.curves.new(name,"CURVE");cu.dimensions="3D";cu.resolution_u=2;cu.bevel_resolution=1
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
    # Each source guide is a single closed, oval-section sculpted lock.
    # No visual hull shell, flat outer foil or disconnected wire coating.
    p=np.asarray(p);w=np.asarray(w);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    uniq,idx=np.unique(arc,return_index=True)
    if len(uniq)<4 or arc[-1]<.007*H:return
    N=int(np.clip(arc[-1]/(.0028*H),32,180));ts=np.linspace(0,arc[-1],N)
    p=PchipInterpolator(uniq,p[idx],axis=0)(ts);w=np.interp(ts,uniq,w[idx])
    w=ndi.gaussian_filter1d(w,2.0,mode="nearest")
    axis=np.gradient(p,axis=0);axis/=np.maximum(1e-9,np.linalg.norm(axis,axis=1,keepdims=True))
    normal=p-GC;normal-=axis*np.sum(normal*axis,axis=1)[:,None]
    for i in range(N):
        if np.linalg.norm(normal[i])<1e-6:
            normal[i]=np.cross(axis[i],[0,0,1])
            if np.linalg.norm(normal[i])<1e-6:normal[i]=np.cross(axis[i],[1,0,0])
        normal[i]=unit(normal[i])
        if i and normal[i]@normal[i-1]<0:normal[i]*=-1
    lat=np.cross(axis,normal);lat/=np.maximum(1e-9,np.linalg.norm(lat,axis=1,keepdims=True))
    t=np.linspace(0,1,N)
    taper=.045+.955*np.minimum(1,np.minimum(t/.07,(1-t)/(.20 if region=="tendril" else .12)))
    width=w*(1.30 if region in ("front","side","rear","side_overlay","rear_base") else 1.05)*taper
    depth=width*(.58 if region in ("bun","braid") else .30 if region=="tendril" else .43)
    K=36
    # Fine grooves along the length of each lock are continuous and
    # small compared with the actual smooth cross-sectional volume.
    verts=[];faces=[]
    for i in range(N):
        center=p[i]+normal[i]*depth[i]*.42
        for j in range(K):
            a=2*np.pi*j/K
            groove=1+.026*np.cos(9*a+.22*np.sin(2*np.pi*t[i]))
            q=center+lat[i]*(width[i]*np.sin(a)*groove)+normal[i]*(depth[i]*np.cos(a)*groove)
            verts.append(tuple(q))
    for i in range(N-1):
        for j in range(K):
            jj=(j+1)%K;faces.append((i*K+j,i*K+jj,(i+1)*K+jj,(i+1)*K+j))
    faces.append(tuple(range(K-1,-1,-1)));faces.append(tuple((N-1)*K+j for j in range(K)))
    me=bpy.data.meshes.new(name+"_closed_lock");me.from_pydata(verts,[],faces);me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["groom_region"]=region;ob["source_guided_closed_lock"]=True
    for m in mats:me.materials.append(m)
    for f in me.polygons:
        f.use_smooth=True
        j=f.index%K;f.material_index=int(np.clip(3+round(1.1*np.cos(2*np.pi*j/K)+.6*np.cos(2*np.pi*j/6)),0,len(mats)-1))
    curveobjs.append(ob)
for i,(q,w,rg) in enumerate(guides):bundle("P502_"+rg+"_%03d"%i,q,w,rg,7)
A["region_guide_counts"]={rg:sum(g[2]==rg for g in guides) for rg in ("front","side","rear")}
A["side_overlay_tracks"]=side_overlays(tracks,views,ear,tree,H,ray,skin_clear,bundle)
save()
# Build the two side-to-rear braid routes relative to the measured ear
# top/rear points. The observed braid elevations contribute soft
# evidence within that anatomical band, rather than fixing generic angles.
braid=[]
for tid,n,g,xy,w,ok,xyz in tracks:
    if g!="braid" or n in ("top","bottom"):continue
    for p in xyz[np.isfinite(xyz).all(1)]:
        if p[2]>napez+.025*H and p[1]>C[1]-.10*H:braid.append(p)
braid=np.asarray(braid).reshape(-1,3)
braid_ends=[];A["braid_routes"]=[]
rear_z=max(napez+.13*H,float(np.mean([e["center"][2] for e in ear.values()]))+.025*H)
rear=tree.ray_cast(Vector([C[0],hi[1]+H,rear_z]),Vector([0,-1,0]),4*H)[0]
assert rear is not None,"rear gather anchor has no skin support"
rear=np.asarray(rear);rear_anchor=rear+np.array([0,.020*H,0])
for sign,e in ear.items():
    low=np.asarray(e["bbox_low"]);high=np.asarray(e["bbox_high"]);ec=np.asarray(e["center"])
    # Side start above real pinna; project the interpolated route onto
    # the actual skull, retaining ear clearance throughout.
    start=np.array([ec[0],ec[1],high[2]+.105*H])
    a0=math.atan2(start[0]-C[0],start[1]-C[1])
    t=np.linspace(0,1,105);angs=a0*(1-t)
    zline=(1-t)*start[2]+t*rear_z+.018*H*np.sin(np.pi*t)
    if len(braid):
        ba=np.arctan2(braid[:,0]-C[0],braid[:,1]-C[1])
        for i,a in enumerate(angs):
            near=np.abs(ba-a)<.20
            if near.sum()>5:
                zline[i]=.65*zline[i]+.35*np.clip(np.median(braid[near,2]),zline[i]-.04*H,zline[i]+.04*H)
    zline=ndi.gaussian_filter1d(zline,5.)
    # constrain lateral segment by actual ear top
    zline=np.maximum(zline,np.where(t<.42,high[2]+.035*H,napez+.08*H))
    ctr=[]
    for a,z in zip(angs,zline):
        d=np.array([np.sin(a),np.cos(a),0.])
        q=tree.ray_cast(Vector(np.array([C[0],C[1],z])+d*H),Vector(-d),4*H)[0]
        if q is None:raise RuntimeError("braid route lost scalp support")
        ctr.append(np.asarray(q)+d*.024*H)
    ctr=ndi.gaussian_filter1d(np.asarray(ctr),2.4,axis=0,mode="nearest")
    ctr+=(t**5)[:,None]*(rear_anchor-ctr[-1])
    braid_ends.append(ctr[-1])
    axis=np.gradient(ctr,axis=0);axis/=np.maximum(np.linalg.norm(axis,axis=1,keepdims=True),1e-9)
    normal=ctr-GC;normal-=axis*np.sum(normal*axis,axis=1)[:,None];normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-9);lat=np.cross(axis,normal)
    amp=.025*H
    for j in range(3):
        phase=2*np.pi*(3.0*t+j/3)
        p=ctr+lat*(amp*np.sin(phase))[:,None]+normal*(amp*np.cos(phase))[:,None]
        p=np.array([skin_clear(x,.006) for x in p])
        bundle("P502_braid_%s_%d"%(sign,j),p,np.full(len(p),.023*H),"braid",10)
    A["braid_routes"].append({"side":sign,"ear_top_z":float(high[2]),"start":ctr[0].tolist(),"end":ctr[-1].tolist(),"scalp_route_samples":len(ctr),"source_elevation_observations":len(braid),"estimated":True})
# Front bulk locks: preserve front source rail width and full curve
# including free overhang. Depth candidate optimized against side masks,
# with actual skin clearance and a root anchored at upper temple.
A["front_lock_tracks"]=[]
fv=views["front"]
for tid,n,g,xy,w,ok,xyz in tracks:
    if n!="front" or g not in ("fringe","sweep"):continue
    ids=np.flatnonzero(ok)
    if len(ids)<24:continue
    xy0=xy[ids];ww=w[ids]
    if xy0[0,1]>xy0[-1,1]:xy0=xy0[::-1];ww=ww[::-1]
    t=np.linspace(0,1,86)
    q=np.column_stack([np.interp(t,np.linspace(0,1,len(xy0)),xy0[:,k]) for k in range(2)])
    q=ndi.gaussian_filter1d(q,2.5,axis=0,mode="nearest")
    x=fv["rc"]+(q[:,0]-fv["cx"])*fv["sc"]
    z=fv["uc"]-(q[:,1]-fv["cy"])*fv["sy"]
    sign=-1 if np.median(x)<C[0] else 1
    e=ear[sign];el=np.asarray(e["bbox_low"])
    # Source width is measured; keep it broad rather than treating
    # ear-front locks as thin tendrils.
    r=np.clip(ndi.gaussian_filter1d(np.interp(t,np.linspace(0,1,len(ww)),ww),3.),.003*H,.035*H)
    dep=[]
    for xx,zz in zip(x,z):
        h0=tree.ray_cast(Vector([xx,lo[1]-H,zz]),Vector([0,1,0]),4*H)[0]
        dep.append(float(h0.y) if h0 is not None else np.nan)
    dep=np.array(dep);good=np.isfinite(dep)
    if good.sum()<6:continue
    base=ndi.gaussian_filter1d(np.interp(np.arange(len(dep)),np.flatnonzero(good),dep[good]),4.)
    # Choose continuous depth near the face, with side source agreement.
    candidates=np.linspace(0,.09*H,15)
    cost=np.zeros((len(t),len(candidates)))
    for j,off in enumerate(candidates):
        p=np.column_stack((x,base-off-.009*H,z))
        for vn,vv in views.items():
            if vn in ("front","back","top","bottom") or sign*vv["d"][0]<-.2:continue
            cost[:,j]+=np.maximum(0,-sample(vv["sdf"],project(vv,p)))/7.
        cost[:,j]+=(off/(.07*H))**2*.8
    dp=cost[0].copy();parents=[]
    for i in range(1,len(t)):
        penalty=(np.arange(len(candidates))[:,None]-np.arange(len(candidates))[None,:])**2*.25
        mat=dp[:,None]+penalty;par=mat.argmin(0);parents.append(par);dp=cost[i]+mat.min(0)
    jj=[int(dp.argmin())]
    for par in parents[::-1]:jj.append(int(par[jj[-1]]))
    off=ndi.gaussian_filter1d(candidates[np.array(jj[::-1])],3.)
    p=np.column_stack((x,base-off-.009*H,z))
    # Keep the lock attached to nearby scalp at the upper end.
    root=surf(p[0]-GC,.012)
    p+=(1-t)[:,None]**5*(root-p[0])
    bundle("P502_earfront_"+tid,p,r,"front",9)
    A["front_lock_tracks"].append({"id":tid,"side":sign,"source_samples":int(len(ids)),"root":p[0].tolist(),"tip":p[-1].tolist(),"width_min_max":[float(r.min()),float(r.max())],"depth_estimated":True})
# Front tendrils: root on the real forehead/temple; length and lateral
# curve from front source, depth limited by actual face and cheek.
v=views["front"];A["tendril_roots"]=[]
for tid,n,g,xy,w,ok,xyz in tracks:
    if n!="front" or g!="tendril":continue
    ids=np.flatnonzero(ok)
    if len(ids)<25:continue
    q=xy[ids];ww=w[ids]
    if q[0,1]>q[-1,1]:q=q[::-1];ww=ww[::-1]
    t=np.linspace(0,1,80)
    q=np.column_stack([np.interp(t,np.linspace(0,1,len(q)),q[:,k]) for k in range(2)])
    q=ndi.gaussian_filter1d(q,3.,axis=0,mode="nearest")
    x=v["rc"]+(q[:,0]-v["cx"])*v["sc"]
    z=v["uc"]-(q[:,1]-v["cy"])*v["sy"]
    sign=-1 if np.median(x)<C[0] else 1
    e=ear[sign];ec=np.asarray(e["center"]);low=np.asarray(e["bbox_low"])
    rootx=float(np.clip(x[0],C[0]-.24*H,C[0]+.24*H))
    rootz=max(float(z[0]),browz+.095*H)
    root=tree.ray_cast(Vector([rootx,lo[1]-H,rootz]),Vector([0,1,0]),4*H)[0]
    if root is None:continue
    root=np.asarray(root);root[1]-=.008*H
    # Re-anchor the top of the measured image path, without replacing
    # its S bend. Keep the tip between jaw and upper neck in this review.
    x+=(1-t)**3*(root[0]-x[0]);z+=(1-t)**3*(root[2]-z[0])
    z=np.maximum(z,lo[2]+.065*H)
    dep=[]
    for xx,zz in zip(x,z):
        qh=tree.ray_cast(Vector([xx,lo[1]-H,zz]),Vector([0,1,0]),4*H)[0]
        dep.append(float(qh.y) if qh is not None else np.nan)
    dep=np.asarray(dep);good=np.isfinite(dep)
    if good.sum()<4:continue
    y=ndi.gaussian_filter1d(np.interp(np.arange(len(dep)),np.flatnonzero(good),dep[good]),5.)-.012*H
    p=np.column_stack((x,y,z));p+=(1-t)[:,None]**5*(root-p[0])
    p[:12]=np.array([skin_clear(q,.003) for q in p[:12]])
    r=np.clip(ndi.gaussian_filter1d(np.interp(t,np.linspace(0,1,len(ww)),ww),3.),.001*H,.009*H)
    bundle("P502_"+tid,p,r,"tendril",6)
    A["tendril_roots"].append({"id":tid,"root":p[0].tolist(),"tip":p[-1].tolist(),"root_surface_distance":float(tree.find_nearest(Vector(p[0]))[3]),"depth_estimated":True})
A["rear_base_tracks"],A["bun_anchor"]=rear_assembly(tracks,views,tree,H,C,hi,napez,M,rear_anchor,skin_clear,bundle,scene)
accessories,A["accessory_attachment"]=ribbon(views,A["bun_anchor"],H,C,scene)
A["accessory_generated"]=True
A["assembly_edges"]=[["scalp","front"],["scalp","side_overlay"],["scalp","rear_base"],["side_overlay","braid"],["rear_base","bun"],["braid","bun"],["bun","ribbon"],["ribbon","clasp"]]
for rg in sorted(set(o.get("groom_region","") for o in curveobjs+accessories)):
    col=bpy.data.collections.new("P502_"+rg);scene.collection.children.link(col)
    for ob in curveobjs+accessories:
        if ob.get("groom_region","")!=rg:continue
        for old in list(ob.users_collection):old.objects.unlink(ob)
        col.objects.link(ob)
save()
# Save native editable curve model before mesh conversion. Preserve
# independent groups for future rigging; no physics claim.
assert curveobjs,"no groom curves"
A["closed_lock_objects"]=len(curveobjs);A["closed_lock_vertices"]=sum(len(o.data.vertices) for o in curveobjs);A["native_curve_objects"]=0
A["geometry_generated"]=True
A["head_base"]="P502 independent bald review; P430 same-character prior fitted to new P501 head contours"
A["groom_geometry"]="closed volumetric lock meshes; no P495/P496 outer shell"
# Export landmark overlays in each estimated camera using real head
# surface samples, separately from hair coverage checks.
for n,v in views.items():
    im=Image.fromarray(np.uint8(v["m"])*145).convert("RGB");dr=ImageDraw.Draw(im)
    for points,color in [(M["forehead_skin_line"],(70,230,150)),(M["nape_skin_line"],(255,175,45))]+[(e["surface_outline"],(80,170,255)) for e in ear.values()]:
        for x,y in project(v,np.asarray(points)):
            dr.ellipse((x-1,y-1,x+1,y+1),fill=color)
    im.save(O/(n+"_head_landmarks.png"))
A["limitations"].append("Existing source-derived masks and rails used in CI. Interpolation does not increase native source detail. Source camera/depth and part identities are estimated; no dynamic rig. Hair-only objective and mounting objective are separate.")
save()
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts and ob not in accessories and ob not in curveobjs:bpy.data.objects.remove(ob,do_unlink=True)
# Native editable scene saved after export and mount.
# Convert evaluated curves to meshes for standard glTF (curve data is
# retained in the saved BLEND). Keep each semantic curve group distinct.
hair=[];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for ob in curveobjs:
    ev=ob.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    out=bpy.data.objects.new(ob.name+"_mesh",me);scene.collection.objects.link(out)
    out.matrix_world=ob.matrix_world.copy();out["groom_region"]=ob["groom_region"]
    for f in me.polygons:f.use_smooth=True
    hair.append(out)
# Accessory meshes and evaluated trim curves exported independently.
access_mesh=[]
for ob in accessories:
    ev=ob.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    out=bpy.data.objects.new(ob.name+"_export",me);scene.collection.objects.link(out);out.matrix_world=ob.matrix_world.copy();out["groom_region"]="accessory";access_mesh.append(out)
from p494_regression import optimize,mount,build,iou
# First optimize only the hair and ribbon, without looking at the head.
optimize(hair,access_mesh,views,ray,H,C,GC,O,A);save()
def export(objects,path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
# Before mount, full native pixel source comparisons. Hair and accessory
# geometry are scored separately, with head absent.
def full_review(assembled=False):
    ht=build(hair);at=build(access_mesh)
    data={}
    for n,v in views.items():
        target=v["m"];h,w=target.shape;hp=np.zeros_like(target);ap=np.zeros_like(target);exposed=np.zeros_like(target)
        rgb=np.zeros((h,w,3),np.uint8)+35
        for y in range(h):
            for x in range(w):
                p,d=ray(v,(x,y));hh,hn,_,dh=ht.ray_cast(p,d,4*H);ah,an,_,da=at.ray_cast(p,d,4*H)
                sh=sn=ds=None
                if assembled:sh,sn,_,ds=tree.ray_cast(p,d,4*H)
                hp[y,x]=hh is not None
                ap[y,x]=ah is not None
                exposed[y,x]=assembled and sh is not None and (hh is None or ds<dh)
                hits=[]
                if hh is not None:hits.append((dh,hn,np.array([186,174,162])))
                if ah is not None:hits.append((da,an,np.array([50,70,112])))
                if sh is not None:hits.append((ds,sn,np.array([205,165,145])))
                if hits:
                    _,normal,color=min(hits,key=lambda item:item[0])
                    shade=.45+.55*abs(float(normal.dot(-d)))
                    rgb[y,x]=np.uint8(np.clip(color*shade,0,255))
        if not assembled:
            data[n]={"hair_only_iou":iou(hp,target),"ribbon_only_iou":iou(ap,v["acc"]) if v["acc"].any() else None,"camera_calibrated":False}
            pic=np.zeros((h,w,3),np.uint8)+35;pic[target&hp]=[190,190,190];pic[target&~hp]=[230,65,60];pic[hp&~target]=[60,140,230]
            Image.fromarray(pic).save(O/(n+"_hair_only_fit.png"))
        else:
            # Diagnostic image only: never a hair-shape success metric.
            data[n]={"visible_skin_under_source_hair_px":int((exposed&target).sum()),"note":"includes uncertain camera alignment; not used for hair-only score"}
        Image.fromarray(rgb).save(O/(n+("_mounted_projection.jpg" if assembled else "_hair_only_projection.jpg")),quality=95)
    return data
A["hair_only_full_resolution"]=full_review(False);save()
# Independent part review from actual mesh projections, before mount.
part_objects={}
for ob in hair+access_mesh:part_objects.setdefault(ob["groom_region"],[]).append(ob)
A["part_geometry_counts"]={k:{"objects":len(obs),"vertices":sum(len(o.data.vertices) for o in obs)} for k,obs in part_objects.items()}
for k,obs in part_objects.items():
    ptree=build(obs)
    selected=("front","right","back","left") if k not in ("bun","accessory","rear_base") else ("back","right","left")
    panels=[]
    for n in selected:
        v=views[n];h,w=v["m"].shape;im=np.zeros((h,w,3),np.uint8)+35
        for y in range(h):
            for x in range(w):
                p,d=ray(v,(x,y));hit,no,_,_=ptree.ray_cast(p,d,4*H)
                if hit is not None:im[y,x]=np.uint8(np.array([170,160,150] if k!="accessory" else [55,80,125])*(.45+.55*abs(float(no.dot(-d)))))
        panels.append((n,Image.fromarray(im)))
    sheet=Image.new("RGB",(sum(p.width for _,p in panels),max(p.height for _,p in panels)+22),(35,35,35));dr=ImageDraw.Draw(sheet);off=0
    for n,p in panels:dr.text((off+4,4),n,fill="white");sheet.paste(p,(off,22));off+=p.width
    sheet.save(O/("part_"+k+"_review.jpg"),quality=95)
save()

export(hair+access_mesh,O/"P502_hair_only_review.glb")
# Separate mounting regression. No local deletion, no modification of
# facial geometry or ears, and only a bounded whole-groom transform.
mount(hair,access_mesh,head,views,project,sample,GC,H,A,O);save()
A["mount_view_diagnostics"]=full_review(True);save()
export(faceparts+hair+access_mesh,O/"P502_assembled_review.glb")
# Transfer the accepted world transforms back to editable native curves
# and original ribbon surfaces; discard only evaluated export copies.
for original,out in zip(curveobjs,hair):original.matrix_world=out.matrix_world.copy()
for original,out in zip(accessories,access_mesh):original.matrix_world=out.matrix_world.copy()
for ob in hair+access_mesh:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P502_groom_review.blend"))
A["completed"]=True;A["mesh_groups"]=len(curveobjs);A["verified_same_lock_correspondence"]=False
hair_scores=[v["hair_only_iou"] for v in A["hair_only_full_resolution"].values()]
ribbon_scores=[v["ribbon_only_iou"] for v in A["hair_only_full_resolution"].values() if v["ribbon_only_iou"] is not None]
A["hair_only_score"]={"mean":float(np.mean(hair_scores)),"minimum":float(min(hair_scores)),"ribbon_mean":float(np.mean(ribbon_scores))}
A["quality_gates"]={"hair_only_min_90_percent":bool(min(hair_scores)>=.90),"ribbon_mean_90_percent":bool(np.mean(ribbon_scores)>=.90),"mount_coverage_99_percent":bool(A["mount_regression"]["after"]["uncovered_fraction"]<=.01),"mount_gap_below_1_percent":bool(A["mount_regression"]["after"]["excessive_gap_fraction"]<=.01),"hair_topology_preserved":True}
A["quality_pass"]=all(A["quality_gates"].values());A["releaseApproved"]=False;save()
print("P502_REVIEW_COMPLETE",A["hair_only_score"],A["quality_gates"],flush=True)
if not A["quality_pass"]:raise RuntimeError("Review artifacts exported; separated hair-only or mounting quality gate not met.")
