"""Shape descriptors from inferred occupancy, not true observed surface geometry."""
import numpy as np
from scipy import ndimage as ndi

def describe(mask,spacing_m):
    v=np.asarray(mask,dtype=bool)
    s=float(spacing_m)
    if v.ndim!=3 or v.sum()<4 or not np.isfinite(s) or s<=0:raise ValueError("invalid volume or spacing")
    pts=np.argwhere(v)[:,::-1].astype(float)*s
    pts[:,2]=(v.shape[0]-1)*s-pts[:,2]
    center=pts.mean(0)
    eig,vec=np.linalg.eigh(np.cov(pts.T))
    axis=vec[:,-1]
    if axis[np.argmax(abs(axis))]<0:axis=-axis
    reliable=bool(eig[-1]>1.2*max(eig[-2],1e-15))
    sections=[]
    for z in np.flatnonzero(v.any(axis=(1,2))):
        y,x=np.where(v[z])
        sections.append({"z_m":float((v.shape[0]-1-z)*s),"width_m":float((x.max()-x.min()+1)*s),"depth_m":float((y.max()-y.min()+1)*s),"area_m2":float(len(x)*s*s)})
    field=ndi.gaussian_filter(np.pad(v.astype(float),2),1)
    boundary=np.pad(v,2)&~ndi.binary_erosion(np.pad(v,2))
    proxy=ndi.laplace(field)[boundary]/s**2
    return {"center_xyz_m":center.tolist(),"principal_axis_xyz":axis.tolist() if reliable else None,"axis_sign_ambiguous":True,"tilt_from_vertical_deg":float(np.degrees(np.arccos(np.clip(abs(axis[2]),0,1)))) if reliable else None,"sections":sections,"curvature_proxy_rms_m2_inverse":float(np.sqrt(np.mean(proxy**2))),"source":"inferred_voxel_occupancy","status":"candidate","auto_approve":False}
