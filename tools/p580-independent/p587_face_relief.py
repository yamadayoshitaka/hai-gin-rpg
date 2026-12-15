"""Image-derived facial relief. No imported face mesh; bounded local vertex offsets."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from recognition import detect_views,REGIONS

def refine(head,views):
    subset={n:v for n,v in views.items() if n in ("front","front_left","front_right")}
    # Recognition at 1024 avoids excessive native detector memory; map coordinates back.
    import cv2
    reduced={}
    for n,v in subset.items():
        h,w=v["rgb"].shape[:2]; factor=min(1.,1024/max(h,w))
        nw,nh=round(w*factor),round(h*factor)
        p=v["projection"].copy()
        p[0]*=nw/w; p[1]*=nh/h
        reduced[n]={**v,"rgb":cv2.resize(v["rgb"],(nw,nh),interpolation=cv2.INTER_AREA),"projection":p}
    detected,fail=detect_views(reduced)
    if "front" not in detected or len(detected)<2:
        return {"applied":False,"reason":"insufficient independent facial landmarks","failures":fail}
    mesh=head.data
    xyz=np.array([tuple(v.co) for v in mesh.vertices],dtype=float)
    tree=BVHTree.FromPolygons([Vector(p) for p in xyz],[tuple(p.vertices) for p in mesh.polygons])
    p=detected["front"]["projection"]; d=np.asarray(subset["front"]["direction"],float)
    inv=np.linalg.pinv(p[:,:3])
    anchors=[]; rejected=0
    ids=sorted(set(i for v in REGIONS.values() for i in v))
    for i in ids:
        obs=[(v["projection"],v["points"][i]) for v in detected.values()]
        a=np.concatenate([q[:,:3] for q,_ in obs]); b=np.concatenate([xy-q[:,3] for q,xy in obs])
        target,_,rank,_=np.linalg.lstsq(a,b,rcond=None)
        if rank<3: continue
        err=max(float(np.linalg.norm(q[:,:3]@target+q[:,3]-xy))/np.linalg.norm(q[0,:3]) for q,xy in obs)
        ray=inv@(detected["front"]["points"][i]-p[:,3])
        hit=tree.ray_cast(Vector(ray+d*2),Vector(-d))[0]
        if hit is None or err>.006: rejected+=1;continue
        hit=np.array(hit); delta=float((target-hit)@d)
        if abs(delta)>.025: rejected+=1;continue
        anchors.append((hit,np.clip(delta,-.008,.008),i))
    if len(anchors)<6:
        return {"applied":False,"reason":"landmark fit unreliable","accepted_anchors":len(anchors),"rejected":rejected,"failures":fail}
    total=np.zeros(len(xyz)); weights=np.zeros(len(xyz))
    for hit,delta,i in anchors:
        distance=np.linalg.norm(xyz-hit,axis=1)
        weight=np.exp(-.5*(distance/.007)**2)
        total+=weight*delta; weights+=weight
    offsets=np.clip(total/np.maximum(1.,weights),-.008,.008)
    before=xyz.copy()
    for v,co in zip(mesh.vertices,xyz+offsets[:,None]*d):v.co=Vector(co)
    mesh.update()
    return {"applied":True,"accepted_anchors":len(anchors),"rejected":rejected,"detected_views":list(detected),"max_displacement_m":float(np.max(np.abs(offsets))),"failures":fail}
