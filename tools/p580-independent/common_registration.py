"""Common orthographic frame; never infer registration from independent bounding boxes."""
import numpy as np
from calibration import calibrate

def register(direction, image_anchors, world_anchors, max_error=.015):
    names=sorted(set(image_anchors)&set(world_anchors))
    if len(names)<4:
        raise ValueError("At least four corresponding anatomical anchors required")
    p,d=calibrate(direction,[0.,0.],1.)
    xyz=np.asarray([world_anchors[n] for n in names],float)
    uv=np.asarray([image_anchors[n] for n in names],float)
    q=xyz@p[:,:3].T
    if np.linalg.matrix_rank(q-q.mean(0))<2:
        raise ValueError("Degenerate anchors")
    qc=q-q.mean(0); uc=uv-uv.mean(0)
    scale=float((qc*uc).sum()/(qc*qc).sum())
    if not np.isfinite(scale) or scale<=0:
        raise ValueError("Invalid common scale")
    origin=uv.mean(0)-scale*q.mean(0)
    projection,d=calibrate(direction,origin.tolist(),scale)
    residual=np.linalg.norm(xyz@projection[:,:3].T+projection[:,3]-uv,axis=1)
    span=max(float(np.ptp(uv,axis=0).max()),1.)
    error=float(residual.max()/span)
    return {"projection":projection,"direction":d,"scale":scale,"origin":origin.tolist(),"anchors":names,"max_relative_error":error,"calibration_gate":error<=max_error}

def register_groups(records, world_anchors):
    result={}
    for record in records:
        key=(record["group"],record["direction"])
        if key in result: raise ValueError("Duplicate reference")
        result[key]=register(record["direction"],record["anchors"],world_anchors)
    return result
