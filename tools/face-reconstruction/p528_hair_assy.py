"""Attach the source-carved P527 rigged hair to the corrected P528 head only.
P527 and P528 originate from the same P516 coordinate system.
This is a re-fit of existing source-derived hair, not a new hair carve."""
import bpy,json,struct,math,os,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
O=Path("work/p528")
mat=Matrix.Identity(4)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(O/"P528_full_face_motion.glb"))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert head and not any("body_neutral" in o.name.lower() for o in head)
before={o.as_pointer() for o in bpy.data.objects}
src=next(Path("work/p528-hair").rglob("P527_hair_motion.glb"))
bpy.ops.import_scene.gltf(filepath=str(src))
bpy.context.view_layer.update()
added=[o for o in bpy.data.objects if o.as_pointer() not in before]
hair=[o for o in added if o.type=="MESH" and "hair_" in (o.name+" "+o.data.name).lower()]
if not hair:hair=[o for o in bpy.context.scene.objects if o.type=="MESH" and "hair_" in (o.name+" "+o.data.name).lower()]
rig=list({m.object for o in hair for m in o.modifiers if m.type=="ARMATURE" and m.object is not None})
if not rig:rig=[o for o in added if o.type=="ARMATURE"]
if not rig:rig=[o for o in bpy.context.scene.objects if o.type=="ARMATURE" and "hair_root" in o.data.bones]
print("P528_HAIR_IMPORT",[(o.name,o.type) for o in added],[(o.name,o.type) for o in rig],flush=True)
assert hair and rig,("missing hair or armature",[(o.name,o.type) for o in added])
added=list(set(added+hair+rig))
for o in hair:
    assert any(m.type=="ARMATURE" and m.object in rig for m in o.modifiers),("unbound hair",o.name)
# Apply the same head transform to the complete armature hierarchy.
roots=[o for o in added if o.parent not in added]
assert roots
for o in roots:o.matrix_world=mat@o.matrix_world
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
def points(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
skin=[o for o in head if "skin" in o.name.lower() or "ear_" in o.name.lower()]
assert skin
def collision():
    dg=bpy.context.evaluated_depsgraph_get();pp=[];ff=[];off=0
    for o in skin:
        e=o.evaluated_get(dg);me=e.to_mesh()
        try:
            pp.extend(e.matrix_world@v.co for v in me.vertices)
            ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons);off+=len(me.vertices)
        finally:e.to_mesh_clear()
    tree=BVHTree.FromPolygons(pp,ff,all_triangles=False);res={}
    for o in hair:
        e=o.evaluated_get(dg);me=e.to_mesh()
        try:
            n=inside=0;max_depth=0.
            stride=max(1,len(me.vertices)//1200)
            for i in range(0,len(me.vertices),stride):
                p=e.matrix_world@me.vertices[i].co;hit,no,_,d=tree.find_nearest(p)
                if hit is None:continue
                dep=-float((p-hit).dot(no));inside+=int(dep>.0034);max_depth=max(max_depth,dep);n+=1
            res[o.name]={"samples":n,"inside_over_0_0034_source_units":inside,"max_signed_penetration_source_units":max_depth}
        finally:e.to_mesh_clear()
    return res
checks={}
for frame in (1,11,21,31,41,61):
    scene.frame_set(frame);bpy.context.view_layer.update();checks[str(frame)]=collision()
scene.frame_set(1);bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
for o in head+hair+rig:o.select_set(True)
bpy.context.view_layer.objects.active=rig[0]
character=os.environ.get("CHARACTER","lucia")
out=O/(character+"_P528_head_hair_motion.glb")
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_animations=True,export_skins=True,export_morph=True,export_morph_normal=True)
with out.open("rb") as g:
    magic,ver,length=struct.unpack("<4sII",g.read(12));n,typ=struct.unpack("<I4s",g.read(8));j=json.loads(g.read(n))
assert magic==b"glTF" and ver==2 and j.get("skins") and j.get("animations")
morphs={n for m in j["meshes"] for n in m.get("extras",{}).get("targetNames",[])}
assert set("AIUEOM")<=morphs
report={"character":character,"source":"P527_hair_motion.glb","head_reference":"P516","transform":[list(row) for row in mat],"head_only":True,"body_generated":False,"hair_parts":[o.name for o in hair],"skins":len(j["skins"]),"animations":[a.get("name","") for a in j["animations"]],"morphs":sorted(morphs),"collision_samples":checks,"runtime_physics":False,"collision_method":"sampled signed nearest surface, open mesh and root contact may affect sign","releaseApproved":False}
(O/"P528_hair_assembly_audit.json").write_text(json.dumps(report,indent=2))
if os.environ.get("P589_GLB_ONLY") != "1":
    # Render four actual assembly views, using the same world scale.
    p=np.concatenate([points(o) for o in hair]);lo,hi=p.min(0),p.max(0);center=Vector((lo+hi)*.5);span=float(np.max(hi-lo))*1.40
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=10;scene.cycles.use_denoising=True
    scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
    scene.world.use_nodes=True;scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.35,.35,.35,1);scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.7
    cd=bpy.data.cameras.new("HairReview");cam=bpy.data.objects.new("HairReview",cd);scene.collection.objects.link(cam);scene.camera=cam;cd.type="ORTHO";cd.ortho_scale=span
    ld=bpy.data.lights.new("HairReviewLight","AREA");light=bpy.data.objects.new("HairReviewLight",ld);scene.collection.objects.link(light);ld.energy=140*span*span;ld.shape="DISK";ld.size=span
    sheet=Image.new("RGB",(4*480,510),(29,34,40));dr=ImageDraw.Draw(sheet)
    for i,(name,v) in enumerate([("front",(0,-1,0)),("left",(1,0,0)),("back",(0,1,0)),("right",(-1,0,0))]):
        d=Vector(v).normalized();cam.location=center+d*span*3;cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        light.location=center+d*span*1.4+Vector((.25,0,.35))*span;light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()
        dest=O/("hair_assy_"+name+".png");scene.render.filepath=str(dest.resolve());bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(dest).convert("RGB"),(i*480,30));dr.text((i*480+8,7),name+" | fitted hair",fill="white")
    sheet.save(O/"P528_hair_assembly_review.jpg",quality=94)
print("P528_HAIR_ASSEMBLY_COMPLETE",report,flush=True)
