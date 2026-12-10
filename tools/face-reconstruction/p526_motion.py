"""P526 post-carving motion review. Existing static head and hair remain untouched.
Parts are geometry-derived regions; explicit overrides are character specific.
GLB animation is a deterministic sway test, not a runtime physics solver."""
import os,json,math,struct,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p526")
audit=json.loads((O/"audit.json").read_text())
character=os.environ["CHARACTER"]
assert audit["source_registration"]["character"]==character and audit["head_mesh_unchanged"]
cfg=json.loads((Path("assets/face-jobs")/character/"three-sheet-v1/hair-source-v2/assembly_registration.json").read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
head_path=next(Path("work/p526-head").rglob(os.environ["HEAD_GLB_NAME"]))
bpy.ops.import_scene.gltf(filepath=str(head_path))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
def world_arrays(obs):
    pp=[];ff=[];off=0
    for o in obs:
        q=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
        pp.append(q);ff.extend(tuple(off+i for i in f.vertices) for f in o.data.polygons);off+=len(q)
    return np.concatenate(pp),ff
hp,hf=world_arrays(head);lo,hi=hp.min(0),hp.max(0);H=float(hi[2]-lo[2])
def digest():
    q,ff=world_arrays(head);h=hashlib.sha256(q.tobytes())
    for f in ff:h.update(np.asarray(f,np.int32).tobytes())
    return h.hexdigest()
head_before=digest();assert head_before==audit["head_geometry_sha256_before"]
import sys
sys.path.insert(0,str(Path(__file__).parent))
from p526_head_pbr import finish_head_pbr
head_lighting=finish_head_pbr(head)
(O/"P526_head_pbr_audit.json").write_text(json.dumps(head_lighting,indent=2))
assert digest()==head_before
tree=BVHTree.FromPolygons([Vector(v) for v in hp],hf,all_triangles=False)
before=set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=str(O/"P526_hair_only.glb"))
hair=[o for o in bpy.context.scene.objects if o not in before and o.type=="MESH"];assert hair
# Join the imported material primitives before simplification so all
# boundaries share the same coordinates. Only this mobile review copy is simplified.
bpy.ops.object.select_all(action="DESELECT")
for q in hair:q.select_set(True)
bpy.context.view_layer.objects.active=hair[0]
bpy.ops.object.join();ob=bpy.context.object
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
ob.name="P526_motion_stock"
# glTF creates separate vertices at material primitive boundaries. Join
# alone does not weld them. Restore one continuous stock before decimation.
bm=bmesh.new();bm.from_mesh(ob.data);v_before=len(bm.verts)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000002*H)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));welded=v_before-len(bm.verts)
bm.to_mesh(ob.data);bm.free();ob.data.update()
print("P526_WELDED_MATERIAL_BOUNDARY",welded,flush=True)
m=ob.modifiers.new("mobile_motion_review","DECIMATE");m.ratio=min(1.,300000/max(1,len(ob.data.polygons)));m.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=m.name)
me=ob.data;me.calc_loop_triangles()
p=np.array([tuple(v.co) for v in me.vertices],np.float32)
f=np.array([tuple(t.vertices) for t in me.loop_triangles],np.int32)
mi=np.array([me.polygons[t.polygon_index].material_index for t in me.loop_triangles],np.int32)
assert len(p)>100 and len(f)>100
materials=list(me.materials);assert materials
import sys
sys.path.insert(0,str(Path(__file__).parent))
from p526_zone_finish import hair_finish
p,zone_gate,zone_report=hair_finish(p,f,mi,materials,hp,H,cfg.get("semantic_preserve_regions"))
me.vertices.foreach_set("co",p.ravel());me.update()
(O/"P526_hair_zone_audit.json").write_text(json.dumps(zone_report,indent=2))
print("P526_ZONE_FINISH",zone_report,flush=True)
# Recognition labels are used only as protection weights. No additional
# visible primitive for each patch, otherwise decimation/export splits it.
for i,mat in enumerate(materials):
    if mat and "detail_preserve" in mat.name.lower():mi[mi==i]=0
me.polygons.foreach_set("material_index",mi) if len(me.polygons)==len(mi) else None
# Decimation discards or distorts the high-density normal field. Rebuild
# area-independent normal smoothing BEFORE separating the motion parts.
for poly in me.polygons:poly.use_smooth=True
me.update()
norm=np.array([tuple(v.normal) for v in me.vertices],np.float32)
def motion_normals(values,faces):
    a=faces.ravel();b=np.roll(faces,-1,axis=1).ravel();n=len(values)
    deg=np.maximum(np.bincount(a,minlength=n)+np.bincount(b,minlength=n),1)
    out=values.copy()
    for _ in range(12):
        avg=np.column_stack([(np.bincount(a,weights=out[b,c],minlength=n)+np.bincount(b,weights=out[a,c],minlength=n))/deg for c in range(3)]).astype(np.float32)
        out=out*.55+avg*.45
    return out/np.maximum(np.linalg.norm(out,axis=1)[:,None],1e-8)
norm=motion_normals(norm,f)
attr=me.color_attributes.get("Color") or me.color_attributes.active_color
assert attr is not None,"vertex color missing after import/decimation"
if attr.domain=="POINT":
    col=np.empty(len(p)*4,np.float32);attr.data.foreach_get("color",col);col=col.reshape(-1,4)
else:
    loopv=np.empty(len(me.loops),np.int32);me.loops.foreach_get("vertex_index",loopv)
    lc=np.empty(len(me.loops)*4,np.float32);attr.data.foreach_get("color",lc);lc=lc.reshape(-1,4)
    nn=np.maximum(np.bincount(loopv,minlength=len(p)),1)
    col=np.column_stack([np.bincount(loopv,weights=lc[:,j],minlength=len(p))/nn for j in range(4)]).astype(np.float32)
# Derive anatomical regions from approved head coordinates (no fixed
# Lucia measurements). Crown and anchored braid remain fixed.
cx=float((hi[0]+lo[0])*.5);cy=float((hi[1]+lo[1])*.5)
half_x=max(float((hi[0]-lo[0])*.5),.01)
x=(p[:,0]-cx)/half_x;y=(p[:,1]-cy)/H;z=(hi[2]-p[:,2])/H
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
# Free ends are classified below the anatomical temple height. A
# character can override normalized thresholds after source review.
rules=cfg.get("motion_regions",{})
root=float(rules.get("root_depth_H",.38));start=float(rules.get("free_start_H",.48))
assert 0<root<start<.95
mobile=smooth((z-root)/max(.12,start-root+.09))
lr=smooth((np.abs(x)-.24)/.40)
front=smooth((-.03-y)/.16);rear=smooth((y-.035)/.16)
side=np.maximum(0,1-front-rear)
scores=np.column_stack((front*lr*(x<0),front*lr*(x>=0),side*lr*(x<0),side*lr*(x>=0),rear*lr*(x<0),rear*lr*(x>=0)))
scores*=mobile[:,None]
labels=["front_L","front_R","side_L","side_R","rear_L","rear_R"]
# Accessory faces are detected by material rather than assumed present.
rib_ids=[i for i,m in enumerate(materials) if m and "ribbon" in m.name.lower()]
access=np.zeros(len(p),np.float32)
if rib_ids:
    rf=f[np.isin(mi,rib_ids)]
    if len(rf):access[np.unique(rf)]=1
    if np.count_nonzero(access)>30:
        depth0=float(np.percentile(z[access>0],35))
        a=access*smooth((z-depth0)/.15)
        scores*=1-a[:,None]
        scores=np.column_stack((scores,a*(x<0),a*(x>=0)));labels+=["accessory_L","accessory_R"]
# Assign each triangle to a single physical mesh, but preserve shared
# coordinates and weights on duplicated seam vertices. Skip absent regions.
face_scores=scores[f].mean(1);part=np.argmax(face_scores,axis=1)+1
part[np.max(face_scores,axis=1)<.24]=0
for j in range(1,len(labels)+1):
    if np.count_nonzero(part==j)<80:part[part==j]=0;scores[:,j-1]=0
active=[j for j in range(1,len(labels)+1) if np.any(part==j)]
names=["cap_fixed"]+labels
# Build two bones per detected region, root fixed to a common head anchor.
arm=bpy.data.armatures.new("HairMotion");rig=bpy.data.objects.new("HairMotion",arm);bpy.context.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="EDIT");base=arm.edit_bones.new("hair_root");base.head=(cx,cy,float(hi[2]));base.tail=(cx,cy,float(hi[2]+.06*H))
chains={}
for j in active:
    ids=np.unique(f[part==j]);zz=p[ids,2]
    top=ids[zz>=np.percentile(zz,75)];bottom=ids[zz<=np.percentile(zz,15)]
    a=p[top].mean(0);c=p[bottom].mean(0);b=(a+c)*.5
    if np.linalg.norm(c-a)<.025*H:c=a+np.array([0,0,-.055*H]);b=(a+c)*.5
    b0=arm.edit_bones.new(names[j]+"_01");b0.head=a;b0.tail=b;b0.parent=base
    b1=arm.edit_bones.new(names[j]+"_02");b1.head=b;b1.tail=c;b1.parent=b0;b1.use_connect=True
    chains[j]=(a,b,c)
bpy.ops.object.mode_set(mode="OBJECT")
# Every duplicated boundary vertex gets the exact same normalized weights.
# Use two strongest regional influences plus the fixed root.
if active:
    maxidx=np.argsort(scores,axis=1)[:,-2:]
else:maxidx=np.zeros((len(p),2),np.int32)
weights={"hair_root":np.ones(len(p),np.float32)}
for j in active:
    a,b,c=chains[j];axis=c-a;length2=max(float(axis@axis),1e-10)
    t=np.clip(((p-a)@axis)/length2,0,1)
    take=(maxidx==j-1).any(1)
    w=np.where(take,scores[:,j-1]*.78,0).astype(np.float32)
    # root influence is intentionally retained through the attachment zone.
    w*=smooth(t/.45)
    tip=smooth((t-.25)/.60)
    weights[names[j]+"_01"]=w*(1-tip)
    weights[names[j]+"_02"]=w*tip
    weights["hair_root"]-=w
total=np.sum(np.stack(list(weights.values())),axis=0)
# If overlapping regions sum above one, renormalize movable influences.
weights["hair_root"]=np.maximum(weights["hair_root"],0)
total=np.maximum(np.sum(np.stack(list(weights.values())),axis=0),1e-8)
for name in weights:weights[name]/=total
# Quantize by bins for efficient Blender group assignment and exact
# shared seam equality; normalize in the exported glTF skin.
parts=[];part_report={}
for j in [0]+active:
    sel=np.flatnonzero(part==j)
    if not len(sel):continue
    ids,inv=np.unique(f[sel].ravel(),return_inverse=True)
    m=bpy.data.meshes.new("hair_"+names[j]);m.from_pydata(p[ids].tolist(),[],inv.reshape(-1,3).tolist());m.update()
    q=bpy.data.objects.new("hair_"+names[j],m);bpy.context.collection.objects.link(q)
    for mat in materials:m.materials.append(mat)
    m.polygons.foreach_set("material_index",mi[sel])
    for poly in m.polygons:poly.use_smooth=True
    color=m.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT");color.data.foreach_set("color",col[ids].ravel())
    m.color_attributes.active_color=color
    try:m.normals_split_custom_set_from_vertices(norm[ids].tolist())
    except (AttributeError,RuntimeError):pass
    for bn,ww in weights.items():
        qv=np.rint(ww[ids]*255).astype(np.int32)
        if not np.any(qv):continue
        vg=q.vertex_groups.new(name=bn)
        for value in np.unique(qv[qv>0]):vg.add(np.flatnonzero(qv==value).tolist(),float(value/255),"REPLACE")
    mod=q.modifiers.new("HairSkin","ARMATURE");mod.object=rig;q.parent=rig;parts.append(q)
    part_report[names[j]]={"vertices":int(len(ids)),"triangles":int(len(sel)),"moving":j!=0,"bones":([names[j]+"_01",names[j]+"_02"] if j else [])}
bpy.data.objects.remove(ob,do_unlink=True)
# Diagnostic gravity-like sway: not actual real-time gravity.
scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=61
for j in active:
    for k in (1,2):
        pb=rig.pose.bones[names[j]+"_%02d"%k];pb.rotation_mode="XYZ"
        amp=math.radians((5 if k==1 else 9) if not names[j].startswith("accessory") else (7 if k==1 else 13))
        for frame,v in [(1,0),(11,1),(21,-.6),(31,.32),(41,-.14),(51,.06),(61,0)]:
            pb.rotation_euler=(amp*v,0,amp*v*(.35 if names[j].endswith("_L") else -.35))
            pb.keyframe_insert(data_path="rotation_euler",frame=frame,group=pb.name)
if rig.animation_data and rig.animation_data.action:rig.animation_data.action.name="HairSwayReview"
def collision(frame):
    scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();inside=0;n=0
    for q in parts:
        ev=q.evaluated_get(dg);m=ev.to_mesh()
        try:
            stride=max(1,int(len(m.vertices)//1000))
            for index in range(0,len(m.vertices),stride):
                v=m.vertices[index]
                pt=ev.matrix_world@v.co;hit,no,_,d=tree.find_nearest(pt)
                if hit is not None:inside+=int((pt-hit).dot(no)<-.002*H);n+=1
        finally:ev.to_mesh_clear()
    return {"samples":n,"inside":inside,"fraction":inside/max(1,n)}
motion={str(frame):collision(frame) for frame in (1,11,21,31,41,61)}
scene.frame_set(1);assert digest()==head_before
def export(objects,name):
    bpy.ops.object.select_all(action="DESELECT")
    for q in objects:q.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str(O/name),export_format="GLB",use_selection=True,export_animations=True,export_skins=True)
export(parts+[rig],"P526_hair_motion.glb")
export(head+parts+[rig],"P526_head_hair_motion.glb")
def glb_meta(path):
    with path.open("rb") as g:
        magic,ver,length=struct.unpack("<4sII",g.read(12));assert magic==b"glTF" and ver==2 and length==path.stat().st_size
        n,typ=struct.unpack("<I4s",g.read(8));assert typ==b"JSON";j=json.loads(g.read(n))
    return {"skins":len(j.get("skins",[])),"animations":[a.get("name","") for a in j.get("animations",[])],"meshes":len(j.get("meshes",[]))}
meta=glb_meta(O/"P526_head_hair_motion.glb")
assert meta["skins"]>0
if active:assert meta["animations"],"motion clip not exported"
spring={"schema":"hair-spring-review-v1","character":character,"coordinate_system":"Blender normalized head, +Z up before glTF export","gravity_world_gltf":[0,-1,0],"runtime_solver_implemented":False,"chains":[{"part":names[j],"bones":[names[j]+"_01",names[j]+"_02"],"stiffness":.45,"damping":.30,"gravity_scale":.8 if names[j].startswith("accessory") else .45,"max_angle_deg":15,"root_bone":"hair_root"} for j in active],"collision_reference":"approved head mesh; runtime collider fitting pending"}
(O/"P526_hair_spring_config.json").write_text(json.dumps(spring,indent=2))
report={"character":character,"part_meshes":part_report,"moving_parts":len(active),"head_unchanged":True,"source_static_quality_pass":audit["quality_pass"],"rig_preview_only":True,"physical_gravity_runtime":False,"deformed_sample_collision":motion,"glb_metadata":meta,"source_triangles":int(len(f)),"seams":"duplicated boundary vertices use same position, color, normal and quantized weights; animated seam quality not visually approved","releaseApproved":False}
(O/"P526_motion_audit.json").write_text(json.dumps(report,indent=2))
print("P526_MOTION_COMPLETE",len(active),meta,motion,flush=True)
