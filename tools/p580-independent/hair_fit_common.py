"""Shared mesh-space attachment correction; independent of character identity."""
import numpy as np
from mathutils import Vector

def fit_attachment(parts,head,tree,lo,hi):
    span=hi-lo; mid=(lo+hi)/2; result={}
    for ob in parts:
        if not ob.name.startswith("braid_"): continue
        # Bound lateral protrusion in front projection and keep strand outside scalp.
        moved=0
        for v in ob.data.vertices:
            p=np.array(v.co); radial=p-mid; radial[2]=0
            n=np.linalg.norm(radial)
            if n<1e-8: continue
            radial/=n; c=mid.copy(); c[2]=p[2]
            hit,_,_,_=tree.ray_cast(Vector(c+radial*max(span)*2),Vector(-radial))
            if hit is None: continue
            h=np.array(hit); depth=float((p-h)@radial)
            cap=span[0]*(.055 if p[1]<mid[1] else .085)
            correction=np.clip(depth,span[0]*.006,cap)-depth
            if abs(correction)>1e-7:
                v.co=Vector(p+radial*correction); moved+=1
        ob.data.update(); result[ob.name]=moved
    return result

def fit_accessories(parts,span):
    # Attach decoration to the visible outer surface of the assembled knot.
    coils=[o for o in parts if o.name.startswith("bun_coil_")]
    if not coils: return {"status":"no knot"}
    points=np.array([tuple(o.matrix_world@v.co) for o in coils for v in o.data.vertices])
    result={}
    for ob in parts:
        if not ob.name.startswith(("hair_ribbon","hair_clasp")): continue
        p=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])
        shift=max(0,float(points[:,1].max()-p[:,1].min()+span[0]*.008))
        ob.location.y+=shift
        result[ob.name]={"outward_translation":shift}
    return result
