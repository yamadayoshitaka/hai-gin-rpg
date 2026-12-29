"""V8+ regression guard: exact protected face contour and region isolation.
This is a reusable validation module; it does not assert V8 has passed.
No GitHub Actions are triggered by this file (commit uses [skip ci]).
"""
import numpy as np

def verify_isolated_deformation(before, after, region_mask, contour_indices,
                                other_region_masks=(), atol=1e-9):
    """Reject any movement outside the authorized region or on face contour.
    before/after: (N,3) world-space positions; masks: (N,) boolean.
    """
    before=np.asarray(before,dtype=np.float64)
    after=np.asarray(after,dtype=np.float64)
    allowed=np.asarray(region_mask,dtype=bool)
    contour=np.asarray(contour_indices,dtype=np.int64)
    if before.ndim!=2 or before.shape[1]!=3 or after.shape!=before.shape:
        raise ValueError("vertex shape mismatch")
    if allowed.shape!=(len(before),):
        raise ValueError("region mask mismatch")
    if np.any(~np.isfinite(before)) or np.any(~np.isfinite(after)):
        raise ValueError("nonfinite vertices")
    if np.any(contour<0) or np.any(contour>=len(before)):
        raise ValueError("contour index out of bounds")
    if np.any(allowed[contour]):
        raise ValueError("protected contour included in editable region")
    for other in other_region_masks:
        other=np.asarray(other,dtype=bool)
        if other.shape!=allowed.shape or np.any(allowed & other):
            raise ValueError("overlapping independent edit regions")
    displacement=np.linalg.norm(after-before,axis=1)
    outside=float(np.max(displacement[~allowed],initial=0))
    contour_error=float(np.max(displacement[contour],initial=0))
    if outside>atol or contour_error>atol:
        raise ValueError("protected vertices moved: outside=%g contour=%g"%(outside,contour_error))
    return {"outside_max_m":outside,"contour_max_m":contour_error,
            "editable_vertices":int(allowed.sum()),"passed":True}

def verify_triangle_orientation(before, after, triangles, min_area_ratio=0.32):
    before=np.asarray(before,float);after=np.asarray(after,float)
    t=np.asarray(triangles,int)
    if t.ndim!=2 or t.shape[1]!=3 or np.any(t<0) or np.any(t>=len(before)):
        raise ValueError("triangle indices invalid")
    def cross(v):
        a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        return np.cross(b-a,c-a)
    a,b=cross(before),cross(after)
    area=np.linalg.norm(a,axis=1);new_area=np.linalg.norm(b,axis=1)
    valid=area>1e-10
    if np.any(new_area[valid]<min_area_ratio*area[valid]):
        raise ValueError("triangle collapse")
    if np.any(np.einsum("ij,ij->i",a[valid],b[valid])<=0):
        raise ValueError("triangle orientation reversed")
    return {"checked_triangles":int(valid.sum()),"passed":True}
