"""Verify actual Blender evaluated vertex access and collision sampling."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.mesh.primitive_cube_add()
ob=bpy.context.object
dg=bpy.context.evaluated_depsgraph_get()
ev=ob.evaluated_get(dg);m=ev.to_mesh()
try:
    points=[ev.matrix_world@v.co for v in m.vertices]
    faces=[tuple(f.vertices) for f in m.polygons]
    tree=BVHTree.FromPolygons(points,faces)
    stride=max(1,int(len(m.vertices)//1000))
    hits=0
    for index in range(0,len(m.vertices),stride):
        hit,no,_,d=tree.find_nearest(ev.matrix_world@m.vertices[index].co)
        if hit is not None:hits+=1
    assert hits==len(m.vertices)
finally:
    ev.to_mesh_clear()
print("P523_EVALUATED_VERTEX_SMOKE_OK",flush=True)
