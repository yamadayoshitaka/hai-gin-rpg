import numpy as np
import bpy
from mathutils import Vector
from recognition import detect_views, REGIONS

def apply(obj, views):
    detected, failures=detect_views(views)
    if "front" not in detected:
        return {"status":"blocked","failures":failures}
    front=detected["front"]
    p=front["projection"]
    mesh=obj.data
    xyz=np.array([tuple(v.co) for v in mesh.vertices])
    uv=xyz@p[:,:3].T+p[:,3]
    direction=np.asarray(views["front"]["direction"])
    depth=xyz@direction
    changes=[]
    for name in ("eye_left","eye_right","mouth"):
        pts=front["points"][list(REGIONS[name])]
        center=pts.mean(axis=0)
        radii=np.maximum(np.ptp(pts,axis=0)/2,1)
        q=((uv-center)/radii)**2
        radial=q.sum(axis=1)
        ids=np.flatnonzero(radial<1)
        if not len(ids): continue
        # Limit cutting to the anterior surface, never the rear skull.
        ids=ids[depth[ids]>=np.percentile(depth[ids],65)]
        if not len(ids): continue
        scale=np.linalg.norm(p[0,:3])
        amount=min(.0025,float(radii.min()/scale)*.25)
        delta=amount*(1-radial[ids])**2
        xyz[ids]-=delta[:,None]*direction
        changes.append({"region":name,"vertices":len(ids),"max_depth":float(delta.max())})
    mesh.vertices.foreach_set("co",xyz.astype(np.float32).ravel())
    mesh.update()
    return {"status":"candidate","regions":changes,"failures":failures,"verified":False}
