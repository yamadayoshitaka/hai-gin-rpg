"""P502 bounded anatomical head refit from P501 4K-derived row measurements.
Existing same-character P430 topology and facial parts are the anatomical
prior; no claim of reconstruction from scratch or of newly verified identity.
All actual mesh edits, shape key edits, ray projections and exports in Blender.
"""
import bpy, numpy as np, json, os, math
from pathlib import Path
from scipy.ndimage import gaussian_filter1d
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
O=Path(os.environ["P502_HEAD_OUT"]);O.mkdir(parents=True,exist_ok=True)
D=json.loads(Path(os.environ["P502_CONTOURS"]).read_text())
assert D["schema"]=="p502-4k-contour-summary-v1" and D["review_only"]
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"]
parts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
assert skin in parts and any("eye_L" in o.name for o in parts) and any("eye_R" in o.name for o in parts)
def verts(ob):
    dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);me=ev.to_mesh()
    p=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear();return p
V=verts(skin);lo=V.min(0);hi=V.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)*.5
assert H>0 and len(V)>1000
z=np.linspace(0,1,len(D["bald"]["front"]["widths_milli"]))
# Profiles are image rows from crown to neck. Opposite views are averaged
# only for widths. Translation is weakly constrained because camera offsets
# and depth of the independently generated drawings are not calibrated.
def width(n):return np.diff(np.asarray(D["bald"][n]["widths_milli"],float),axis=1).ravel()/1000
tx=(width("front")+width("back"))*.5
ty=(width("left_profile")+width("right_profile"))*.5
target={"front":width("front"),"back":width("back"),"left_profile":width("left_profile"),"right_profile":width("right_profile"),"left_45":width("left_45"),"right_45":width("right_45")}
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
def profile(p,a):
    t=(hi[2]-p[:,2])/H;r=(p[:,0]-C[0])*math.cos(a)+(p[:,1]-C[1])*math.sin(a)
    vals=[]
    for s in z:
        rr=r[abs(t-s)<.012]
        vals.append(float(np.ptp(rr)/H) if len(rr)>4 else np.nan)
    vals=np.asarray(vals);good=np.isfinite(vals)
    return np.interp(z,z[good],vals[good])
px=profile(V,0);py=profile(V,math.pi/2)
# Crown and cropped neck endpoints are not trusted. Avoid excessive
# deformations in the eyes, nose, ears, and mouth.
fade=np.clip(np.minimum((z-.035)/.10,(.90-z)/.10),0,1)
sx=1+gaussian_filter1d(np.clip(tx/np.maximum(px,.10)-1,-.12,.12)*fade,max(1.4,len(z)*.045))
sy=1+gaussian_filter1d(np.clip(ty/np.maximum(py,.10)-1,-.10,.10)*fade,max(1.4,len(z)*.045))
def deform(p,amount):
    q=p.copy();t=(hi[2]-q[:,2])/H
    q[:,0]=C[0]+(q[:,0]-C[0])*(1+amount*(np.interp(t,z,sx)-1))
    q[:,1]=C[1]+(q[:,1]-C[1])*(1+amount*(np.interp(t,z,sy)-1));return q
def metrics(p):
    return {n:float(np.mean(abs(profile(p,a)[int(.12*len(z)):int(.85*len(z))]-target[n][int(.12*len(z)):int(.85*len(z))]))) for n,a in angles.items()}
before=metrics(V);candidates=[]
for v in (0.,.25,.5,.75,1.):
    m=metrics(deform(V,v));candidates.append((float(np.mean(list(m.values()))),v,m))
_,amount,after=min(candidates,key=lambda x:x[0])
# Apply identical spatial field to every existing face mesh, including
# all shape key coordinate sets. No duplicated overlaid nose/ear patches.
for ob in parts:
    mat=np.asarray(ob.matrix_world,dtype=float);inv=np.linalg.inv(mat)
    def change(seq):
        a=np.empty(len(seq)*3,np.float32);seq.foreach_get("co",a);a=a.reshape(-1,3).astype(float)
        world=a@mat[:3,:3].T+mat[:3,3]
        new=deform(world,amount)@inv[:3,:3].T+inv[:3,3]
        seq.foreach_set("co",new.astype(np.float32).ravel())
    keys=ob.data.shape_keys
    if keys:
        for key in keys.key_blocks:change(key.data)
        # Basis is also stored in the mesh vertex array.
        a=np.empty(len(ob.data.vertices)*3,np.float32);keys.key_blocks[0].data.foreach_get("co",a);ob.data.vertices.foreach_set("co",a)
    else:change(ob.data.vertices)
    ob.data.update()
# Bounded mesh smoothing, protecting central facial landmarks.
from scipy.sparse import coo_matrix
me=skin.data
edges=np.asarray([tuple(e.vertices) for e in me.edges],dtype=np.int32)
n=len(me.vertices)
ii=np.r_[edges[:,0],edges[:,1]];jj=np.r_[edges[:,1],edges[:,0]]
adj=coo_matrix((np.ones(len(ii)),(ii,jj)),shape=(n,n)).tocsr()
deg=np.maximum(np.asarray(adj.sum(axis=1)).ravel(),1)
mat=np.asarray(skin.matrix_world,dtype=float);inv=np.linalg.inv(mat)
a=np.array([tuple(v.co) for v in me.vertices])
world=a@mat[:3,:3].T+mat[:3,3]
r=(world-C)/H
side=np.clip((np.abs(r[:,0])-.09)/.12,0,1)
rear=np.clip((r[:,1]+.01)/.10,0,1)
neck=np.clip((.30-(world[:,2]-lo[2])/H)/.12,0,1)
weight=np.maximum(np.maximum(side,rear),neck)
weight*=np.clip((.92-(world[:,2]-lo[2])/H)/.15,0,1)
q=world.copy()
for _ in range(24):
    for step in (.50,-.42):
        q+=step*weight[:,None]*(adj@q/deg[:,None]-q)
delta=q-world
length=np.linalg.norm(delta,axis=1)
delta*=np.minimum(1,.025*H/np.maximum(length,1e-12))[:,None]
local=delta@inv[:3,:3].T
def apply_delta(seq):
    arr=np.array([tuple(v.co) for v in seq])+local
    seq.foreach_set("co",arr.astype(np.float32).ravel())
if me.shape_keys:
    for k in me.shape_keys.key_blocks:apply_delta(k.data)
    a=np.array([tuple(v.co) for v in me.shape_keys.key_blocks[0].data],np.float32)
    me.vertices.foreach_set("co",a.ravel())
else:apply_delta(me.vertices)
for f in me.polygons:f.use_smooth=True
me.update()
bpy.context.view_layer.update()
final=verts(skin);actual=metrics(final)
report={"revision":"P502","review_only":True,"releaseApproved":False,"source_measurements":D["schema"],"head_prior":"P430 same-character mesh","source_native_detail_recovered":False,"fit_amount":amount,"profile_mae_before":before,"profile_mae_after":actual,"predicted_mae":after,"independent_existing_face_objects":[o.name for o in parts if o!=skin],"not_independently_separated":["external nose","external ears","eyelid skin","outer lip skin"],"top_bottom_not_used_for_head_fit":True,"source_identity_semantic_approval":False,"quality_pass":False,"trace_rows":len(z),"skin_smoothing_passes":24,"skin_displacement_max":float(np.max(np.linalg.norm(delta,axis=1))),"texture_seam_rebake_completed":False}
# Actual Blender BVH surface projections, with source width overlays.
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
vv=[ev.matrix_world@v.co for v in me.vertices];ff=[tuple(p.vertices) for p in me.polygons];tree=BVHTree.FromPolygons(vv,ff,all_triangles=False);ev.to_mesh_clear()
W=384;panel=Image.new("RGB",(W*3,(W+22)*2),(30,34,40));draw=ImageDraw.Draw(panel)
for i,(n,a) in enumerate(angles.items()):
    r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0]);im=np.zeros((W,W,3),np.uint8)+35
    for y in range(W):
        zz=hi[2]+.04*H-y/(W-1)*1.08*H
        for x in range(W):
            p=C+r*((x/(W-1)-.5)*1.08*H)+d*2*H;p[2]=zz
            hit,no,_,_=tree.ray_cast(Vector(p),Vector(-d),4*H)
            if hit is not None:im[y,x]=np.uint8(np.array([208,174,158])*(.45+.55*abs(no.dot(Vector(d)))))
    q=Image.fromarray(im);dr=ImageDraw.Draw(q)
    for j in np.linspace(3,len(z)-4,65).astype(int):
        yy=(z[j]+.04)/1.08*(W-1);ww=target[n][j]/1.08*(W-1)
        for xx in ((W-1)/2-ww/2,(W-1)/2+ww/2):dr.ellipse((xx-1,yy-1,xx+1,yy+1),fill=(100,230,165))
    x=i%3*W;y=i//3*(W+22);panel.paste(q,(x,y+22));draw.text((x+4,y+3),n+" | width guide",fill="white")
panel.save(O/"P502_bald_comparison.jpg",quality=94)
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
bpy.ops.export_scene.gltf(filepath=str(O/"P502_bald_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P502_bald_review.blend"))
report["completed"]=True
(O/"audit.json").write_text(json.dumps(report,indent=2))
print("P502_BALD_COMPLETE",amount,before,actual,flush=True)
