"""Run: blender -b -P build_mannequin.py -- input.json output.blend
Input: body.sections[] = {id, rings_mm: [[[x,y,z],...], ...]}.
Each ring has equal vertex count and consistent winding. No inferred dimensions.
"""
import bpy
import json
import math
import sys
from pathlib import Path

def build(data):
    if data.get("unit") != "mm":
        raise ValueError("unit must be mm")
    sections = data["body"]["sections"]
    if not sections:
        raise ValueError("No body sections")
    prepared = []
    ids = set()
    for section in sections:
        name = section["id"]
        if not isinstance(name, str) or not name or name in ids:
            raise ValueError("Invalid or duplicate section id")
        ids.add(name)
        rings = section["rings_mm"]
        if len(rings) < 2 or len(rings[0]) < 3:
            raise ValueError(name + ": insufficient rings")
        n = len(rings[0])
        vertices = []
        for ring in rings:
            if len(ring) != n:
                raise ValueError(name + ": inconsistent ring size")
            for p in ring:
                if len(p) != 3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
                    raise ValueError(name + ": missing or invalid coordinate")
                vertices.append(tuple(v / 1000 for v in p))
        faces = [tuple(reversed(range(n)))]
        for j in range(len(rings)-1):
            for k in range(n):
                a = j*n+k
                b = j*n+(k+1)%n
                faces.append((a,b,b+n,a+n))
        faces.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
        prepared.append((name,vertices,faces))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    for name, vertices, faces in prepared:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        if mesh.validate():
            raise ValueError(name + ": invalid mesh")
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        for poly in mesh.polygons:
            poly.use_smooth = True
    bpy.context.scene["character_id"] = data["characterId"]

if __name__ == "__main__":
    source, target = sys.argv[sys.argv.index("--")+1:]
    build(json.loads(Path(source).read_text(encoding="utf-8")))
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
