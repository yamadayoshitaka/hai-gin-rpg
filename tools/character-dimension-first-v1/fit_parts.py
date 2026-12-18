"""blender -b skinned.blend -P fit_parts.py -- input.json fitted.blend
parts: [{id,category,attachment,vertices_mm,faces}]
Vertices are explicit coordinates in attachment-local axes, not world coordinates.
Rigid bone attachment only; deformable clothing and hair require a later stage.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Matrix

def fit(data):
    if data.get("unit")!="mm" or bpy.context.scene.get("character_id")!=data["characterId"]:
        raise ValueError("Input mismatch")
    markers={o["attachment_id"]:o for o in bpy.context.scene.objects if "attachment_id" in o}
    prepared=[]
    seen=set()
    for p in data["parts"]:
        name=p["id"]
        if name in seen or bpy.data.objects.get("part_"+name):
            raise ValueError("Duplicate part: "+name)
        seen.add(name)
        if p["category"] not in ("face","hair","clothing","equipment"):
            raise ValueError("Invalid category")
        marker=markers[p["attachment"]]
        vertices=[]
        for v in p["vertices_mm"]:
            if len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):
                raise ValueError("Invalid vertex")
            vertices.append(tuple(x/1000 for x in v))
        faces=p["faces"]
        if len(vertices)<3 or not faces:
            raise ValueError("Empty part")
        for f in faces:
            if len(f)<3 or len(set(f))!=len(f) or any(type(i)!=int or not 0<=i<len(vertices) for i in f):
                raise ValueError("Invalid face")
        prepared.append((p,marker,vertices,faces))
    for p,marker,vertices,faces in prepared:
        name="part_"+p["id"]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(vertices,[],faces)
        if mesh.validate():
            raise ValueError("Invalid mesh: "+name)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent=marker
        obj.matrix_parent_inverse=Matrix.Identity(4)
        obj.matrix_basis=Matrix.Identity(4)
        obj["part_id"]=p["id"]
        obj["category"]=p["category"]
        obj["attachment_id"]=p["attachment"]
        for poly in mesh.polygons:
            poly.use_smooth=True
    bpy.context.view_layer.update()

if __name__=="__main__":
    source,target=sys.argv[sys.argv.index("--")+1:]
    fit(json.loads(Path(source).read_text(encoding="utf-8")))
    Path(target).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
