"""blender -b -P tools/inspect_existing_hair_glb.py -- input.glb report.json"""
import bpy
import sys
import json
from pathlib import Path

src, dst = map(Path, sys.argv[sys.argv.index("--")+1:])
if src.resolve() == dst.resolve() or dst.exists():
    raise ValueError("Report must be a new file")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src.resolve()))
meshes = []
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    name = obj.name.lower()
    meshes.append({
        "name": obj.name,
        "hair_candidate": any(t in name for t in ("hair","fringe","bang","braid","sideburn","ponytail")),
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "uv_layers": [u.name for u in obj.data.uv_layers],
        "materials": [s.material.name if s.material else None for s in obj.material_slots],
        "location": list(obj.location),
        "rotation_deg": [v*180/3.141592653589793 for v in obj.rotation_euler],
        "scale": list(obj.scale),
        "dimensions": list(obj.dimensions),
        "parent": obj.parent.name if obj.parent else None,
        "shape_keys": [k.name for k in obj.data.shape_keys.key_blocks] if obj.data.shape_keys else [],
        "modifiers": [m.type for m in obj.modifiers]
    })
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps({"source":str(src),"meshes":meshes},ensure_ascii=False,indent=2),encoding="utf-8")
