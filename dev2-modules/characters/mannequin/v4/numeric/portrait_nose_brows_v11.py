"""V11 signed numeric brow/nose basis on effective existing mannequin mesh.

No portrait read, no fit loop, no depth inferred from frontal image, no source
GLB mutation. Brow depths only preserve each strand's existing embedding on
actual face; nose controls exclusively operate in front XY.
"""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d
from anatomical_precision_v4 import front_z,reframe
from local_precision_v8 import compact,smooth

REGISTRY={}
def _reg(key,amp,unit,group,meaning):
    REGISTRY[key]={"id":key,"minimum":-amp,"maximum":amp,"default":0.,
        "unit":unit,"group":group,"observable":"front_xy_candidate","meaning":meaning}

for s in ("L","R"):
    g="brow_"+s
    _reg(f"brow.{s}.translate_x_m",.0045,"m",g,"signed world X translation")
    _reg(f"brow.{s}.translate_y_m",.0035,"m",g,"vertical translation")
    _reg(f"brow.{s}.angle_deg",12.,"deg",g,"signed XY rotation in world coordinates")
    _reg(f"brow.{s}.width_ratio",.20,"ratio",g,"additive longitudinal width ratio")
    _reg(f"brow.{s}.thickness_ratio",.30,"ratio",g,"additive follicle envelope height ratio")
    _reg(f"brow.{s}.arch_m",.002,"m",g,"center arch height relative to ends")
    _reg(f"brow.{s}.tail_y_m",.0018,"m",g,"smooth independent outer tail height")
_reg("nose.alar_width_ratio",.20,"ratio","nose","additive lower nose bilateral width")
_reg("nose.ridge_width_ratio",.22,"ratio","nose","additive ridge section width")
_reg("nose.base_y_m",.004,"m","nose","vertical translation of lower nose/base, with compact continuity")
for s in ("L","R"):
    _reg(f"nose.{s}.alar_x_m",.0018,"m","nose_"+s,"positive lateral/outward alar lobe shift")
    _reg(f"nose.{s}.nostril_width_ratio",.18,"ratio","nose_"+s,"additive width of existing nostril region")
    _reg(f"nose.{s}.nostril_y_m",.0015,"m","nose_"+s,"vertical adjustment of existing nostril region")

def _profile(profile):
    if not isinstance(profile,dict):raise ValueError("Profile must be dict")
    out={k:0. for k in REGISTRY}
    for k,v in profile.items():
        s=REGISTRY.get(k)
        if not s or isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not s["minimum"]<=v<=s["maximum"]:
            raise ValueError("Invalid V11 brow/nose control: "+str(k))
        out[k]=float(v)
    return out

def nose_delta(v,p):
    x,y,z=v.T
    # Front-only smooth mask; no Z displacement. Nose depth remains V10 anatomy.
    front=smooth((z-.126)/.017)
    d=np.zeros_like(v,dtype=float)
    alar=compact((y-1.5285)/.014)*smooth((.023-abs(x))/.009)
    ridge=compact((y-1.555)/.022)*smooth((.0155-abs(x))/.006)
    base=compact((y-1.527)/.011)*smooth((.022-abs(x))/.009)
    d[:,0]+=x*(p["nose.alar_width_ratio"]*alar+p["nose.ridge_width_ratio"]*ridge)*front
    d[:,1]+=p["nose.base_y_m"]*base*front
    for s,sign in (("L",1),("R",-1)):
        xx=x*sign
        wing=compact((xx-.0107)/.009)*compact((y-1.529)/.010)
        # Existing anatomical nostril support; no new painted hole.
        nost=compact((xx-.0072)/.0055)*compact((y-1.523)/.0060)
        d[:,0]+=sign*(p[f"nose.{s}.alar_x_m"]*wing+
             p[f"nose.{s}.nostril_width_ratio"]*(xx-.0072)*nost)*front
        d[:,1]+=p[f"nose.{s}.nostril_y_m"]*nost*front
    return d

def _brow_delta(side,v,before,after,t,p):
    if len(v)%20:raise ValueError("Unexpected V10 5x4 eyebrow ring layout")
    a=np.asarray(v,float).reshape(-1,5,4,3)
    centers=a.mean(2);roots=centers[:,0]
    sign=1 if side=="L" else -1
    u=(roots[:,0]*sign-np.min(roots[:,0]*sign))/np.ptp(roots[:,0])
    k=f"brow.{side}."
    # Envelope thickness comes from signed actual root offsets around measured
    # centerline rather than painting or collapsing a brush.
    dif=(u[:,None]-u[None,:])/.085
    weights=np.exp(-.5*dif*dif)
    line=weights@roots[:,1]/weights.sum(1)
    residual=roots[:,1]-line
    xy=centers[:,:,:2].copy()
    xy[:,:,1]+=p[k+"thickness_ratio"]*residual[:,None]
    xy[:,:,1]+=p[k+"arch_m"]*np.sin(np.pi*u[:,None])**2
    xy[:,:,1]+=p[k+"tail_y_m"]*smooth((u[:,None]-.55)/.45)
    pivot=np.median(roots[:,:2],axis=0)
    diff=xy-pivot
    diff[:,:,0]*=1+p[k+"width_ratio"]
    ang=np.deg2rad(p[k+"angle_deg"]);c,s=np.cos(ang),np.sin(ang)
    xy=pivot+np.einsum("ij,...j->...i",np.array([[c,-s],[s,c]]),diff)
    xy+=np.array([p[k+"translate_x_m"],p[k+"translate_y_m"]])
    before_z=front_z(before,t,centers[:,:,:2].reshape(-1,2)).reshape(centers.shape[:2])
    after_z=front_z(after,t,xy.reshape(-1,2)).reshape(centers.shape[:2])
    if np.any(~np.isfinite(after_z)) or np.any(after_z<.107) or np.any(before_z<.107):
        raise ValueError("Brow transform lost the anterior skin at "+side)
    # Only depth adjustment is strand attachment preservation; never portrait fit.
    z=after_z+(centers[:,:,2]-before_z)
    new=np.concatenate([xy,z[:,:,None]],axis=2)
    out=reframe(a,new).reshape(v.shape)
    return out-v

def fields(old,triangles,profile):
    """Return mesh name -> full XYZ delta. Missing mesh/key is zero.
    Invalid values/attachment are rejected rather than silently clipped.
    Full geometry/contact checks remain consumer's responsibility.
    """
    p=_profile(profile)
    if not any(p.values()):return {}
    oldbody=np.asarray(old["ContinuousBody"],float)
    t=triangles["ContinuousBody"]
    body_d=nose_delta(oldbody,p)
    out={}
    if np.any(abs(body_d)>1e-12):out["ContinuousBody"]=body_d
    body=oldbody+body_d
    for side in ("L","R"):
        pref=f"brow.{side}.";n="Eyebrow_"+side
        if any(v for k,v in p.items() if k.startswith(pref)) or "ContinuousBody" in out:
            q=_brow_delta(side,old[n],oldbody,body,t,p)
            if np.any(abs(q)>1e-10):out[n]=q
    return out

def brow_trace(v,side):
    """Stable centerline from existing root positions, medial -> lateral."""
    root=np.asarray(v).reshape(-1,5,4,3)[:,0].mean(1)
    sign=1 if side=="L" else -1
    u=sign*root[:,0];u=(u-u.min())/np.ptp(u)
    tags={"inner":.08,"inner_mid":.28,"center":.50,"arch":.65,"outer_mid":.82,"outer":.96}
    pts={}
    for k,v in tags.items():
        ix=np.argsort(abs(u-v))[:max(8,len(root)//12)]
        pts[k]=np.median(root[ix],axis=0)
    return pts

def traces(old,triangles):
    """Flat named semantic XYZ correspondence candidates.
    Nose landmarks are actual ray/gradient candidates, not definitive
    anatomical labels. Nostril = existing local front depth valley.
    """
    out={}
    for side in ("L","R"):
        for tag,v in brow_trace(old["Eyebrow_"+side],side).items():
            out[f"brow.{side}.{tag}"]=v
    body=np.asarray(old["ContinuousBody"]);t=triangles["ContinuousBody"]
    xy=np.column_stack([np.zeros(85),np.linspace(1.518,1.539,85)])
    z=front_z(body,t,xy)
    valid=(xy[:,1]>1.5186)&(xy[:,1]<1.5268)
    dy=np.gradient(gaussian_filter1d(z,1.),xy[:,1])
    k=np.argmax(np.where(valid,dy,-np.inf))
    out["nose.base"]=np.r_[xy[k],z[k]]
    valid=(xy[:,1]>1.525)&(xy[:,1]<1.5388)
    k=np.argmax(np.where(valid,z,-np.inf))
    out["nose.tip"]=np.r_[xy[k],z[k]]
    bridge=np.array([[0.,1.555]])
    out["nose.bridge"]=np.r_[bridge[0],front_z(body,t,bridge)[0]]
    for side,sign in (("L",1),("R",-1)):
        # Lateral alar edge: strongest measured lateral slope within lower nose.
        xs=np.linspace(.008,.019,38);ys=np.linspace(1.524,1.533,25)
        xy=np.stack(np.meshgrid(sign*xs,ys),axis=-1).reshape(-1,2)
        depth=front_z(body,t,xy).reshape(len(ys),len(xs))
        dx=-np.gradient(gaussian_filter1d(depth,.8,axis=1),xs,axis=1)
        dx[:,[0,-1]]=-np.inf;dx-=.06*abs(ys[:,None]-1.528)*1000
        iy,ix=np.unravel_index(np.argmax(dx),dx.shape)
        out[f"nose.{side}.alar"]=np.array([sign*xs[ix],ys[iy],depth[iy,ix]])
        # Existing front visible nostril recess candidate (not a new cut cavity).
        # Compare medial columella and lateral wing along each horizontal slice;
        # an inferior vertical valley could otherwise select plain cheek skin.
        xs=np.linspace(.003,.013,41);ys=np.linspace(1.521,1.527,31)
        xy=np.stack(np.meshgrid(sign*xs,ys),axis=-1).reshape(-1,2)
        depth=front_z(body,t,xy).reshape(len(ys),len(xs))
        span=8;val=np.minimum(np.roll(depth,span,axis=1),np.roll(depth,-span,axis=1))-depth
        val-=.06*abs(ys[:,None]-1.5248)
        val[:,:span]=-np.inf;val[:,-span:]=-np.inf
        iy,ix=np.unravel_index(np.argmax(val),val.shape)
        out[f"nose.{side}.nostril"]=np.array([sign*xs[ix],ys[iy],depth[iy,ix]])
        yy=np.full(35,1.555);xx=np.linspace(.002,.013,35)
        zz=front_z(body,t,np.column_stack([sign*xx,yy]))
        g=-np.gradient(gaussian_filter1d(zz,.8),xx);g[[0,-1]]=-np.inf
        k=int(np.argmax(g))
        out[f"nose.{side}.ridge_edge"]=np.array([sign*xx[k],yy[k],zz[k]])
    return out
