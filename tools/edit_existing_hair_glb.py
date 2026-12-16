"""Run: blender -b -P tools/edit_existing_hair_glb.py -- input.glb edits.json output.glb
JSON maps exact hair mesh object names to local offset, rotation_deg, scale,
and optional vertex_offsets (vertex index -> local XYZ delta).
Use only verified hair mesh names; face meshes must not be selected.
"""
import bpy
import sys
import json
import math
import struct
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
# For scale-only edits preserve the original GLB binary and all other nodes.
if all(set(spec) == {"scale"} for spec in edits.values()):
    raw = src.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", raw)
    assert magic == b"glTF" and version == 2 and length == len(raw)
    size, kind = struct.unpack_from("<I4s", raw, 12)
    assert kind == b"JSON"
    doc = json.loads(raw[20:20+size])
    for name, spec in edits.items():
        matches = [n for n in doc["nodes"] if n.get("name") == name and "mesh" in n]
        if len(matches) != 1 or "matrix" in matches[0]:
            raise ValueError("Cannot safely scale node: " + name)
        node = matches[0]
        node["scale"] = [a*b for a,b in zip(node.get("scale",[1,1,1]),spec["scale"])]
    data = json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    data += b" " * (-len(data)%4)
    tail = raw[20+size:]
    dst.write_bytes(struct.pack("<4sII",magic,version,20+len(data)+len(tail))+struct.pack("<I4s",len(data),b"JSON")+data+tail)
else:
    bpy.ops.export_scene.gltf(filepath=str(dst.resolve()), export_format="GLB")
