"""V10 global image-registration stage, BEFORE any local landmark fitting.
The reference stays fixed. Only similarity camera proxy is estimated from
corresponding, independently measured stable facial landmarks. The returned
2D transform is NOT a 3D GLB edit or a physical camera calibration.
"""
import numpy as np

def fit_similarity(reference_xy, mannequin_xy, weights=None):
    r=np.asarray(reference_xy,float);m=np.asarray(mannequin_xy,float)
    if r.shape!=m.shape or r.ndim!=2 or r.shape[1]!=2 or len(r)<3:
        raise ValueError("Need at least three paired 2D points")
    if not np.isfinite(r).all() or not np.isfinite(m).all():
        raise ValueError("Non-finite anchors")
    w=np.ones(len(r)) if weights is None else np.asarray(weights,float)
    if w.shape!=(len(r),) or (w<=0).any() or not np.isfinite(w).all():
        raise ValueError("Invalid weights")
    w=w/w.sum()
    rc=np.sum(r*w[:,None],axis=0);mc=np.sum(m*w[:,None],axis=0)
    x=m-mc;y=r-rc
    h=(x*w[:,None]).T@y
    u,s,vt=np.linalg.svd(h)
    d=np.diag([1,np.linalg.det(u@vt)])
    rotation=u@d@vt
    denominator=np.sum(w*np.sum(x*x,axis=1))
    if denominator<1e-12:raise ValueError("Degenerate model anchors")
    scale=np.trace(np.diag(s)@d)/denominator
    if not .5<scale<2:raise ValueError("Implausible scale")
    translation=rc-scale*mc@rotation
    transformed=scale*m@rotation+translation
    errors=np.linalg.norm(transformed-r,axis=1)
    return {"scale":float(scale),"rotation":rotation.tolist(),
            "translation":translation.tolist(),"errors_px":errors.tolist(),
            "weighted_rmse_px":float(np.sqrt(np.sum(w*errors**2))),
            "status":"2d_projection_registration_only",
            "requires":"physical_camera_calibration_and_head_shape_fit_before_glb_approval"}

def verify_fit(reference_xy,mannequin_xy,fit):
    m=np.asarray(mannequin_xy,float);r=np.asarray(reference_xy,float)
    pred=fit["scale"]*m@np.asarray(fit["rotation"])+np.asarray(fit["translation"])
    return float(np.mean(np.linalg.norm(pred-r,axis=1)))
