"""Interpolate source silhouette supports; never treat generated views as observations."""
import numpy as np
from scipy.interpolate import PchipInterpolator

def interpolate_supports(angles,profiles,targets):
    # A left boundary at theta is the negative right support at theta+180.
    # Pool redundant opposite-direction observations, in common world coordinates.
    groups={}
    for a,(lo,hi) in zip(angles,profiles):
        lo=np.asarray(lo,float);hi=np.asarray(hi,float)
        if lo.shape!=hi.shape or not np.isfinite(lo).all() or not np.isfinite(hi).all() or np.any(lo>hi):
            raise ValueError("invalid source support profile")
        groups.setdefault(round(a%360,6),[]).append(hi)
        groups.setdefault(round((a+180)%360,6),[]).append(-lo)
    keys=np.array(sorted(groups),float)
    values=np.stack([np.median(np.stack(groups[k]),axis=0) for k in keys])
    if len(keys)<4:raise ValueError("insufficient angular supports")
    # Two samples at either end preserve periodic derivatives across 0/360.
    x=np.r_[keys[-2:]-360,keys,keys[:2]+360]
    y=np.concatenate([values[-2:],values,values[:2]],axis=0)
    f=PchipInterpolator(x,y,axis=0,extrapolate=False)
    out=[]
    for t in targets:
        hi=f(t%360);lo=-f((t+180)%360)
        mid=(hi+lo)/2;half=np.maximum((hi-lo)/2,0)
        out.append((mid-half,mid+half))
    return out

def selftest():
    z=np.linspace(0,2,17)
    # Circular synthetic section: all interpolated views must retain the same support.
    width=.2+.3*np.sin(z*np.pi/2)
    p=interpolate_supports([0,45,90,180,270],[(-width,width)]*5,[15,75,135,225,315])
    assert all(np.allclose(lo,-width) and np.allclose(hi,width) for lo,hi in p)
    p=interpolate_supports([0,90,180,270],[(-width,width)]*4,[15,195])
    assert np.allclose(p[0][0],-p[1][1])
def dense_support_feedback(v,dirs,lo,hi,ppu,cx,top,weight,gradient):
    """Exact per-row extrema over all directions using 2D convex hull support vertices.
    For each row the hull has the same extrema as the full set of vertices.
    Only auxiliary gradients use sparse extremal feedback; observed gradients remain unchanged.
    """
    from scipy.spatial import ConvexHull,QhullError
    h,na=lo.shape
    q=top+ppu*(2-v[:,2])-.5
    row=np.rint(q).astype(int)
    valid=(q>=-.5)&(q<=h-.5)&(row>=0)&(row<h)
    ids=np.flatnonzero(valid);order=ids[np.argsort(row[ids],kind="stable")]
    groups=np.split(order,np.flatnonzero(np.diff(row[order]))+1) if len(order) else []
    d=np.zeros_like(v);ws=np.zeros(len(v));tot=np.zeros(na);count=np.zeros(na)
    for idx in groups:
        if not len(idx):continue
        k=row[idx[0]];pts=v[idx,:2]
        if len(idx)>=3:
            try:idx=idx[ConvexHull(pts).vertices];pts=v[idx,:2]
            except QhullError:pass
        pr=pts@dirs.T*ppu+cx
        amin=pr.argmin(axis=0);amax=pr.argmax(axis=0)
        a=np.arange(na);mn=pr[amin,a];mx=pr[amax,a]
        ok=np.isfinite(lo[k])&np.isfinite(hi[k])
        dl=np.where(ok,lo[k]-mn,0.);dh=np.where(ok,hi[k]-mx,0.)
        tot+=np.abs(dl)+np.abs(dh);count+=2*ok
        if gradient:
            for selected,delta in ((amin,dl),(amax,dh)):
                ix=idx[selected[ok]]
                move=np.clip(delta[ok]/ppu,-.045,.045)
                np.add.at(d[:,:2],ix,dirs[ok]*move[:,None]*weight)
                np.add.at(ws,ix,weight)
    good=count>0
    return tot[good]/count[good],d,ws

def dense_selftest():
    a=np.deg2rad(np.arange(360));dirs=np.c_[np.cos(a),np.sin(a)]
    v=np.array([[x,y,1.] for x,y in [(-1,-1),(-1,1),(1,1),(1,-1),(0,0)]],float)
    # A square has exact angular support |cos|+|sin|, including at 1-degree steps.
    expected=np.abs(dirs).sum(axis=1);lo=np.full((3,360),np.nan);hi=lo.copy()
    lo[1]=-expected;hi[1]=expected
    e,d,w=dense_support_feedback(v,dirs,lo,hi,1.,0.,.5,.01,True)
    assert len(e)==360 and np.max(e)<1e-10 and np.max(np.abs(d))<1e-10
    assert len(interpolate_supports([0,20,45,90,180,270],[(-np.ones(5),np.ones(5))]*6,[k for k in range(360) if k not in (0,20,45,90,180,270)]))==354
if __name__=="__main__":selftest();dense_selftest();print("1-degree angular interpolation and dense support self-tests passed")
