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
if __name__=="__main__":selftest();print("angular interpolation self-test passed")
