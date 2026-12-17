"""Generic frontal displacement field. Requires explicit mesh-to-reference calibration.
Coordinates are iris-normalized, x image-right, y image-down. Depth is preserved.
"""
import math

def deform(vertices, reference, target, origin_xz, iris_spacing, front_weights, radius=.35, limit=.12):
    if not math.isfinite(iris_spacing) or iris_spacing<=0:
        raise ValueError("invalid calibration")
    if not (0<radius<=1 and 0<limit<=.2):
        raise ValueError("invalid deformation limits")
    if len(vertices)!=len(front_weights):
        raise ValueError("missing per-vertex frontal weights")
    if any(r.get("unit")!="iris_spacing_ratio" for r in (reference,target)):
        raise ValueError("incompatible coordinates")
    controls=[]
    for group, points in reference["groups"].items():
        other=target["groups"][group]
        if points.keys()!=other.keys(): raise ValueError("unmatched landmarks")
        for key,a in points.items():
            b=other[key]
            if not all(math.isfinite(v) for v in (*a,*b)): raise ValueError("invalid landmark")
            dx,dy=b[0]-a[0],b[1]-a[1]
            mag=math.hypot(dx,dy)
            factor=min(1,limit/mag) if mag else 1
            controls.append((a,dx*factor,dy*factor))
    if not controls: raise ValueError("no controls")
    result=[]
    max_move=0
    for (x,y,z),w in zip(vertices,front_weights):
        if not all(math.isfinite(v) for v in (x,y,z,w)) or not 0<=w<=1:
            raise ValueError("invalid vertex or weight")
        u=(origin_xz[0]-x)/iris_spacing
        v=(origin_xz[1]-z)/iris_spacing
        sx=sy=sw=0.
        for a,dx,dy in controls:
            q=math.hypot(u-a[0],v-a[1])/radius
            if q>=1: continue
            k=(1-q)**4*(4*q+1)
            sx+=k*dx;sy+=k*dy;sw+=k
        dx=w*iris_spacing*sx/max(1.,sw)
        dz=w*iris_spacing*sy/max(1.,sw)
        result.append((x-dx,y,z-dz))
        max_move=max(max_move,math.hypot(dx,dz))
    return result,{"control_count":len(controls),"max_displacement_model_units":max_move,
                   "depth_preserved":True,"geometry_fit_verified":False,"auto_approve":False}
