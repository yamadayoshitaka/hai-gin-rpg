"""Estimate projection from explicit 3D/2D anchor correspondences."""
import numpy as np

def calibrate(anchors,max_rmse_px=5):
    if len(anchors)<6 or max_rmse_px<=0:
        raise ValueError("at least six anchors required")
    if any(a.get("reviewed") is not True for a in anchors):
        raise ValueError("unreviewed anchor")
    x=np.asarray([a["xyz"]+[1] for a in anchors],dtype=float)
    y=np.asarray([a["pixel"] for a in anchors],dtype=float)
    if x.shape!=(len(anchors),4) or y.shape!=(len(anchors),2) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("invalid anchor coordinates")
    fit,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank<4: raise ValueError("degenerate anchor geometry")
    rmse=float(np.sqrt(np.mean(np.sum((x@fit-y)**2,axis=1))))
    if rmse>max_rmse_px: raise ValueError("projection residual exceeds tolerance")
    return {"rows":fit.T.tolist(),"rmsePx":rmse,"reviewed":False,"reviewRequired":True}
