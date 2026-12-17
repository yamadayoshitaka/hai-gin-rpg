"""Fuse calibrated orthographic part boxes; do not invent unseen geometry."""
import numpy as np
def fuse(observations,frames):
    axes={"front":(0,1),"back":(0,-1),"right":(1,1),"left":(1,-1)}
    bounds=[[],[],[]]
    for view,r in observations.items():
        axis,sign=axes[view];f=frames[view]
        width,height=float(f["width_m"]),float(f["height_m"])
        center=np.asarray(f["center_xyz"],float)
        if width<=0 or height<=0 or center.shape!=(3,) or not np.isfinite([width,height,*center]).all():raise ValueError("invalid calibration")
        a,b,c,d=r["bbox"]
        if not 0<=a<c<=1 or not 0<=b<d<=1:raise ValueError("invalid box")
        u=sorted([center[axis]+sign*(q-.5)*width for q in (a,c)])
        z=sorted([center[2]+(.5-q)*height for q in (b,d)])
        bounds[axis].append(u);bounds[2].append(z)
    merged=[np.mean(x,axis=0).tolist() if x else None for x in bounds]
    dims=[b[1]-b[0] if b else None for b in merged]
    centers=[sum(b)/2 if b else None for b in merged]
    disagreement=[float(np.ptp(x,axis=0).max()) if len(x)>1 else None for x in bounds]
    return {"dimensions_xyz_m":dims,"center_xyz_m":centers,"bounds_xyz_m":merged,"disagreement_m":disagreement,"rotation_deg":None,"curvature":None,"attachment_anchor":None,"status":"candidate","auto_approve":False}
