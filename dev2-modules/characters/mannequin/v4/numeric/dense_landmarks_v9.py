"""High-density 2D landmark sampling for mannequin projection regression.

Anchors are externally measured, NOT inferred by this module. Dense samples
must never be reported as independent observations. 2D evidence alone does not
resolve depth. Shape fitting must pass v8_contour_isolation_guard.
"""
import numpy as np

TARGETS={"eyes":320,"eye_corners":160,"orbit":160,"nose":240,
         "mouth":320,"hairline":240,"brows":160}

def resample_polyline(anchors, count, closed=False):
    a=np.asarray(anchors,dtype=np.float64)
    if a.ndim!=2 or a.shape[1]!=2 or len(a)<2 or count<2:
        raise ValueError("expected >=2 xy anchors and count >=2")
    if not np.isfinite(a).all():raise ValueError("nonfinite anchors")
    if closed:a=np.vstack([a,a[0]])
    seg=np.linalg.norm(np.diff(a,axis=0),axis=1)
    keep=np.r_[True,seg>1e-10]
    a=a[keep]
    if len(a)<2:raise ValueError("degenerate contour")
    distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    s=np.linspace(0,distance[-1],count,endpoint=not closed)
    return np.column_stack([np.interp(s,distance,a[:,i]) for i in range(2)])

def make_landmark_master(anchor_groups):
    """group -> list of polylines, each with at least 2 measured anchors."""
    if set(anchor_groups)!=set(TARGETS):
        raise ValueError("missing or unknown landmark group")
    out={}
    for name,total in TARGETS.items():
        curves=anchor_groups[name]
        if not curves:raise ValueError("empty group "+name)
        if total < len(curves)*2:raise ValueError("too many curves")
        # deterministic even allocation, no duplication of claimed evidence
        counts=[total//len(curves)+(i<total%len(curves)) for i in range(len(curves))]
        out[name]=[resample_polyline(c,n).tolist() for c,n in zip(curves,counts)]
    assert sum(sum(len(c) for c in curves) for curves in out.values())==1600
    return {"landmarks":out,"count":1600,
            "source":"interpolated samples of supplied measured anchors",
            "independent_observations":False,"depth_observable":False,
            "status":"candidate_not_calibrated"}

def compare_correspondences(reference,rendered):
    """Both masters must be calibrated to identical pixel/camera coordinates."""
    a,b=reference["landmarks"],rendered["landmarks"]
    if a.keys()!=b.keys():raise ValueError("group mismatch")
    errors={}
    for key in a:
        if len(a[key])!=len(b[key]):raise ValueError("curve mismatch")
        x=np.concatenate([np.asarray(c) for c in a[key]])
        y=np.concatenate([np.asarray(c) for c in b[key]])
        if x.shape!=y.shape:raise ValueError("sample mismatch")
        e=np.linalg.norm(x-y,axis=1)
        errors[key]={"mean_px":float(e.mean()),"max_px":float(e.max())}
    return errors
