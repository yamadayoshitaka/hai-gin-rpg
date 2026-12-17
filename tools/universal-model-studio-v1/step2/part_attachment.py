"""Candidate attachment from two aligned occupancy masks on a shared ZYX grid."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

def estimate(parent,child,spacing_m,origin_xyz=(0,0,0),max_gap_m=.02):
    a,b=np.asarray(parent,bool),np.asarray(child,bool)
    s=float(spacing_m);o=np.asarray(origin_xyz,float)
    if a.ndim!=3 or a.shape!=b.shape or not a.any() or not b.any() or not np.isfinite(s) or s<=0 or o.shape!=(3,) or not np.isfinite(o).all() or not np.isfinite(max_gap_m) or max_gap_m<0:raise ValueError("invalid aligned volumes")
    def xyz(v):
        p=np.argwhere(v&~ndi.binary_erosion(v))[:,::-1].astype(float)
        p[:,2]=v.shape[0]-1-p[:,2]
        return o+(p+.5)*s
    p,q=xyz(a),xyz(b)
    dist,idx=cKDTree(p).query(q)
    nearest=float(dist.min())
    overlap=int((a&b).sum())
    near=dist<=nearest+s
    pa=p[idx[near]].mean(0);ca=q[near].mean(0)
    delta=ca-pa;norm=np.linalg.norm(delta)
    return {"parent_anchor_xyz_m":pa.tolist(),"child_anchor_xyz_m":ca.tolist(),"anchor_direction_xyz":(delta/norm).tolist() if norm>1e-12 else None,"nearest_surface_center_distance_m":nearest,"overlap_volume_m3":float(overlap*s**3),"contact_sample_count":int(near.sum()),"within_candidate_gap":bool(nearest<=max_gap_m+s),"status":"candidate","source":"inferred_occupancy","collision_verified":False,"auto_approve":False}
