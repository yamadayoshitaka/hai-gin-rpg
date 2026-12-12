"""Reference-only scoring and bounded Blender geometry regression."""
import time
from pathlib import Path
import bpy
import cv2
import numpy as np

def project(objects, projection, shape):
    h,w=shape
    mask=np.zeros((h,w),np.uint8)
    deps=bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        ev=obj.evaluated_get(deps)
        mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            xyz=np.asarray([tuple(ev.matrix_world@v.co) for v in mesh.vertices])
            if not len(xyz):
                continue
            uv=np.rint(xyz@projection[:,:3].T+projection[:,3]).astype(np.int32)
            for tri in mesh.loop_triangles:
                cv2.fillConvexPoly(mask,uv[list(tri.vertices)],255)
        finally:
            ev.to_mesh_clear()
    return mask

def compare(actual, reference):
    a=actual>0
    b=reference>0
    union=np.count_nonzero(a|b)
    if not union or not b.any():
        raise ValueError("Empty reference")
    intersection=np.count_nonzero(a&b)
    return {"iou":float(intersection/union),
            "missing":int(np.count_nonzero(b&~a)),
            "excess":int(np.count_nonzero(a&~b))}

def evaluate(objects, views, out=None):
    reports={}
    for name,view in views.items():
        ref=view["mask"]
        actual=project(objects,np.asarray(view["projection"]),ref.shape)
        reports[name]=compare(actual,ref)
        if out is not None:
            path=Path(out)
            path.mkdir(parents=True,exist_ok=True)
            a,b=actual>0,ref>0
            error=np.zeros((*ref.shape,3),np.uint8)
            error[a&b]=(100,100,100)
            error[b&~a]=(255,0,0)
            error[a&~b]=(0,0,255)
            if not cv2.imwrite(str(path/(name+"_difference.jpg")),error):
                raise IOError("Cannot save difference map")
    if not reports:
        raise ValueError("No calibrated reference views")
    return reports

def regress(objects, views, propose, out, limit=1000, seconds=600, threshold=.95):
    """Propose must change vertex positions only, without topology changes."""
    if not 1<=limit<=10000 or seconds<=0:
        raise ValueError("Invalid regression budget")
    start=time.monotonic()
    best=evaluate(objects,views)
    history=[]
    for i in range(limit):
        if min(r["iou"] for r in best.values())>=threshold or time.monotonic()-start>=seconds:
            break
        snapshot=[(o,[v.co.copy() for v in o.data.vertices]) for o in objects]
        try:
            propose(objects,views,best,i)
            bpy.context.view_layer.update()
            candidate=evaluate(objects,views)
            accepted=all(candidate[k]["iou"]>=best[k]["iou"]-1e-9 for k in best) and any(candidate[k]["iou"]>best[k]["iou"]+1e-9 for k in best)
        except Exception:
            for o,coords in snapshot:
                for v,p in zip(o.data.vertices,coords):
                    v.co=p
                o.data.update()
            raise
        if accepted:
            best=candidate
        else:
            for o,coords in snapshot:
                for v,p in zip(o.data.vertices,coords):
                    v.co=p
                o.data.update()
            bpy.context.view_layer.update()
        history.append({"iteration":i+1,"accepted":accepted,"worst_iou":min(r["iou"] for r in best.values())})
        if len(history)>=20 and not any(r["accepted"] for r in history[-20:]):
            break
    final=evaluate(objects,views,out)
    return {"reference_views":final,"history":history,"silhouette_gate":all(r["iou"]>=threshold for r in final.values()),"releaseApproved":False}

def inspection_angles(step=1):
    if not 1<=step<=360:
        raise ValueError("Invalid angle step")
    return [(axis,angle) for axis in ("horizontal","vertical") for angle in range(0,360,step)]
