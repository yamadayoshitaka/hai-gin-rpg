"""Review assembly: retain prior hair; replace only the face with image-derived P587 head."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
face,prior,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(prior))
names={"hair_"+n for n in ("accessory_L","accessory_R","cap_fixed","front_L","front_R","rear_L","rear_R","side_L","side_R")}
hair=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name in names]
assert {o.name for o in hair}==names,"Missing prior hair"
skin=bpy.data.objects.get("skin")
assert skin and skin.type=="MESH"
def coords(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])
old=coords(skin)
def summary(o):
    p=coords(o)
    return {"vertices":len(p),"min":p.min(0).tolist(),"max":p.max(0).tolist()}
before={o.name:summary(o) for o in hair}
keep=set(hair)
for o in hair:
    for m in o.modifiers:
        if m.type=="ARMATURE" and m.object: keep.add(m.object)
    p=o.parent
    while p: keep.add(p);p=p.parent
for o in list(keep):
    p=o.parent
    while p: keep.add(p);p=p.parent
# Preserve world transforms of retained objects while removing old face objects.
for o in list(bpy.context.scene.objects):
    if o not in keep:
        bpy.data.objects.remove(o,do_unlink=True)
existing=set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=str(face))
new=[o for o in bpy.context.scene.objects if o not in existing]
heads=[o for o in new if o.type=="MESH" and o.name.startswith("UnifiedHead")]
assert len(heads)==1
head=heads[0]; world=head.matrix_world.copy()
head.parent=None;head.matrix_world=world
for o in new:
    if o!=head:bpy.data.objects.remove(o,do_unlink=True)
p=coords(head)
# Uniform scale from old skin bounding dimensions; align the new head, never deform prior hair.
span=np.ptp(p,axis=0); target=np.ptp(old,axis=0)
scale=float(np.median(target/np.maximum(span,1e-9)))
assert .1<scale<10,"Unexpected scale"
offset=(old.min(0)+old.max(0))/2-scale*(p.min(0)+p.max(0))/2
head.matrix_world=Matrix.Translation(Vector(offset))@Matrix.Scale(scale,4)@head.matrix_world
bpy.context.view_layer.update()
assert before=={o.name:summary(o) for o in hair},"Hair geometry changed in assembly"
head.name="ImageDerivedHead"
# Keep only required objects, with original hair hierarchy and any linked armatures.
bpy.ops.object.select_all(action="DESELECT")
for o in keep|{head}:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out))
meshes={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
assert names.issubset(meshes) and "ImageDerivedHead" in meshes
assert set(meshes)==names|{"ImageDerivedHead"},"Unexpected old face mesh"
for name,a in before.items():
    b=summary(meshes[name])
    assert np.allclose(a["min"],b["min"],atol=1e-5,rtol=0) and np.allclose(a["max"],b["max"],atol=1e-5,rtol=0),"Hair bounds changed on roundtrip: "+name
print("P588",json.dumps({"new_face":"P587 image-derived","hair":"P586_best","hair_meshes":len(names),"old_face_exported":False,"hair_bounds_preserved":True,"scale":scale,"offset":offset.tolist(),"review_only":True,"fit_independently_validated":False,"new_face_rigged":False,"bytes":out.stat().st_size}),flush=True)
