import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_parts import animate
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
spec=json.loads(src.read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
parts={}
for part in spec["parts"]:
    path=(src.parent/part["mesh"]).resolve()
    if not path.is_relative_to(src.parent.resolve()) or path.suffix.lower()!=".glb":raise ValueError("Invalid source mesh")
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path))
    imported=set(bpy.data.objects)-before
    pivot=bpy.data.objects.new(part["id"],None);bpy.context.collection.objects.link(pivot)
    pivot.location=Vector(part["pivot"])
    bpy.context.view_layer.update()
    for o in imported:
        if o.parent not in imported:
            world=o.matrix_world.copy();o.parent=pivot;o.matrix_world=world
    if part["id"] in parts:raise ValueError("Duplicate part")
    parts[part["id"]]=pivot
for part in spec["parts"]:
    o=parts[part["id"]]
    if part.get("parent"):
        world=o.matrix_world.copy();o.parent=parts[part["parent"]];o.matrix_world=world
    p=o.location.copy();r=o.rotation_euler.copy()
    if part["kind"] in ("leaf","branch","grass"):
        a=math.radians(float(part.get("wind_degrees",5)))
        animate(o,"wind",[(1,p,r),(21,p,(r.x+a,r.y,r.z)),(41,p,r),(61,p,(r.x-a,r.y,r.z)),(81,p,r)])
    if "fall_offset" in part:
        animate(o,"fall",[(1,p,r),(45,p+Vector(part["fall_offset"]),(r.x+math.pi/2,r.y,r.z))])
out.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"vegetation-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"vegetation-review.glb").resolve()),export_format="GLB",export_animations=True,export_animation_mode="NLA_TRACKS")
(out/"audit.json").write_text(json.dumps({"status":"review_only","parts":list(parts),"limitations":["requires authored part GLBs","no automatic segmentation","no burn or cut geometry","animation export unverified"]}))
