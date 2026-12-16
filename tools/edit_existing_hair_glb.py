"""Run: blender -b -P tools/edit_existing_hair_glb.py -- input.glb edits.json output.glb
JSON maps exact hair mesh object names to local offset, rotation_deg, scale,
and optional vertex_offsets (vertex index -> local XYZ delta).
Use only verified hair mesh names; face meshes must not be selected.
"""
import bpy
import sys
import json
import math
from pathlib import Path
from mathutils import Vector, Euler

src, config, dst = map(Path, sys.argv[sys.argv.index("--")+1:])
if src.resolve() == dst.resolve() or dst.exists():
    raise ValueError("Output must be a new file")
edits = json.loads(config.read_text(encoding="utf-8"))
if not edits:
    raise ValueError("No edits specified")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src.resolve()))
for name, spec in edits.items():
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        raise ValueError("Unknown mesh: " + name)
    if not any(token in name.lower() for token in ("hair", "fringe", "bang", "braid", "sideburn", "ponytail")):
        raise ValueError("Not an identified hair mesh: " + name)
    obj.data = obj.data.copy()
    obj.location += Vector(spec.get("offset", [0,0,0]))
    obj.rotation_mode = "XYZ"
    obj.rotation_euler.rotate(Euler(tuple(math.radians(v) for v in spec.get("rotation_deg", [0,0,0])), "XYZ"))
    obj.scale = tuple(a*b for a,b in zip(obj.scale, spec.get("scale", [1,1,1])))
    for index, delta in spec.get("vertex_offsets", {}).items():
        obj.data.vertices[int(index)].co += Vector(delta)
    obj.data.update()
dst.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(dst.resolve()), export_format="GLB")
