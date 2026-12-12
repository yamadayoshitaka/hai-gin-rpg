"""Blender background prototype; not a production asset."""
import bpy,sys,json
from pathlib import Path
import numpy as np
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
v=np.load(src/"hull.npy",allow_pickle=False)
meta=json.loads((src/"hull.json").read_text())
dims=meta["dimensions"]; shape=v.shape
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
verts=[];faces=[];lookup={}
def vertex(p):
    if p not in lookup:
        lookup[p]=len(verts);verts.append(tuple((p[i]/shape[i]-(.5 if i<2 else 0))*dims[i] for i in range(3)))
    return lookup[p]
sides=[
((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),
((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),
((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),
((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),
((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),
((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
for x,y,z in np.argwhere(v):
    for (dx,dy,dz),corners in sides:
        q=(x+dx,y+dy,z+dz)
        if all(0<=q[i]<shape[i] for i in range(3)) and v[q]: continue
        faces.append(tuple(vertex((x+a,y+b,z+c)) for a,b,c in corners))
mesh=bpy.data.meshes.new("measured_hull");mesh.from_pydata(verts,[],faces);mesh.update()
obj=bpy.data.objects.new("measured_hull_review_only",mesh);bpy.context.collection.objects.link(obj);bpy.context.view_layer.objects.active=obj;obj.select_set(True)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"hull-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"hull-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","vertices":len(verts),"faces":len(faces),"limitations":["six views only","no interior","no UV or animation","no regression validation"]},indent=2))
