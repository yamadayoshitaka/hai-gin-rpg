"""P586: non-destructive P535 baseline inspection, run with Blender --python."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
src,out=map(Path,args[:2])
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
names={"hair_"+p for p in ("accessory_L","accessory_R","cap_fixed","front_L","front_R","rear_L","rear_R","side_L","side_R")}
parts={}
for obj in bpy.context.scene.objects:
    if obj.type!="MESH" or obj.name not in names: continue
    points=[obj.matrix_world @ v.co for v in obj.data.vertices]
    parts[obj.name]={"vertices":len(points),"min":[min(v[i] for v in points) for i in range(3)],"max":[max(v[i] for v in points) for i in range(3)],"armature_modifiers":[m.object.name for m in obj.modifiers if m.type=="ARMATURE" and m.object]}
if set(parts)!=names: raise RuntimeError("Missing baseline hair parts: "+str(names-set(parts)))
audit={"source_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"hair_parts":parts,"actions":[a.name for a in bpy.data.actions],"status":"baseline_only","geometry_modified":False}
(out/"p586_baseline_audit.json").write_text(json.dumps(audit,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/"p586_baseline.blend"))
