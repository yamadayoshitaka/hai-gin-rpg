"""Geometric inspection only; novel angles have no source-image accuracy score."""
import bpy
import numpy as np

def inspect_360(objects):
    deps=bpy.context.evaluated_depsgraph_get()
    clouds=[]
    for obj in objects:
        evaluated=obj.evaluated_get(deps)
        mesh=evaluated.to_mesh()
        try:
            clouds.append(np.asarray([tuple(evaluated.matrix_world@v.co) for v in mesh.vertices]))
        finally:
            evaluated.to_mesh_clear()
    points=np.concatenate(clouds)
    if not len(points) or not np.isfinite(points).all():
        raise ValueError("Invalid evaluated geometry")
    result=[]
    for plane in ("horizontal","vertical"):
        for degree in range(360):
            a=np.deg2rad(degree)
            c,s=np.cos(a),np.sin(a)
            u=np.array([c,s,0]) if plane=="horizontal" else np.array([1,0,0])
            v=np.array([0,0,1]) if plane=="horizontal" else np.array([0,c,s])
            x=points@u;y=points@v
            result.append({"plane":plane,"degree":degree,"width":float(np.ptp(x)),"height":float(np.ptp(y))})
    return {"angles":result,"finite_geometry":True,"reference_accuracy_verified":False,
            "scope":"projected extents only; no occlusion or local shape validation"}
