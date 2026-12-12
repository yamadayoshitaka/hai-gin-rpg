"""Conservative local correction of newly reconstructed geometry."""
import numpy as np
import bpy
from regression import project, compare

def inspect_mesh(obj):
    mesh=obj.data
    points=np.asarray([tuple(v.co) for v in mesh.vertices])
    neighbors=[set() for _ in points]
    for e in mesh.edges:
        a,b=e.vertices
        neighbors[a].add(b); neighbors[b].add(a)
    residual=np.zeros(len(points))
    for i,adj in enumerate(neighbors):
        if adj:
            residual[i]=np.linalg.norm(points[i]-points[list(adj)].mean(axis=0))
    return points,neighbors,residual

def correct(obj, views, protected=(), iterations=12, max_shift=.00025):
    if obj.data.shape_keys:
        raise ValueError("Local correction must precede morph generation")
    protected=set(protected)
    def scores():
        return [compare(project([obj],v["projection"],v["mask"].shape),v["mask"]) for v in views]
    baseline=scores()
    history=[]
    for _ in range(iterations):
        points,neighbors,residual=inspect_mesh(obj)
        cutoff=max(max_shift,float(np.percentile(residual,95)))
        candidates=[i for i,r in enumerate(residual) if r>cutoff and i not in protected and neighbors[i]]
        if not candidates:
            break
        for i in candidates:
            delta=(points[list(neighbors[i])].mean(axis=0)-points[i])*.25
            norm=np.linalg.norm(delta)
            obj.data.vertices[i].co=points[i]+delta*min(1.,max_shift/max(norm,1e-12))
        obj.data.update()
        bpy.context.view_layer.update()
        trial=scores()
        accepted=all(t["iou"]>=b["iou"] for t,b in zip(trial,baseline))
        history.append({"vertices":len(candidates),"accepted":accepted})
        if not accepted:
            for v,p in zip(obj.data.vertices,points):
                v.co=p
            obj.data.update()
            bpy.context.view_layer.update()
            break
        baseline=trial
    return {"history":history,"scores":baseline,"local_shape_verified":False}
