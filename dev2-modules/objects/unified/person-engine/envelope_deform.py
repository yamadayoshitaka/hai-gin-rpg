import numpy as np
from envelope_proposal import REGIONS

def deform(vertices,proposal,*,experimental=False):
    if not experimental and not (proposal.get("approved") and proposal.get("applyToAnatomy")):
        raise ValueError("unreviewed envelope")
    v=np.asarray(vertices,dtype=float)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all(): raise ValueError("invalid vertices")
    h=np.ptp(v[:,1])
    if h<=0: raise ValueError("invalid height")
    t=(v[:,1].max()-v[:,1])/h
    anchors=[(0.,1.,1.)]
    for name,(lo,hi) in REGIONS.items():
        r=proposal.get("regions",{}).get(name)
        if r is None: continue
        if not experimental and not r.get("reviewed"): raise ValueError("unreviewed region")
        w,d=float(r["widthScale"]),float(r["depthScale"])
        if not (.92<=w<=1.08 and .92<=d<=1.08): raise ValueError("out of bounds")
        anchors.append(((lo+hi)/2,w,d))
    anchors.append((1.,1.,1.))
    a=np.asarray(anchors)
    i=np.clip(np.searchsorted(a[:,0],t)-1,0,len(a)-2)
    u=(t-a[i,0])/(a[i+1,0]-a[i,0])
    u=u*u*(3-2*u)
    scales=a[i,1:]*(1-u[:,None])+a[i+1,1:]*u[:,None]
    out=v.copy()
    center=np.median(v[:,[0,2]],axis=0)
    out[:,[0,2]]=center+(v[:,[0,2]]-center)*scales
    assert np.array_equal(out[:,1],v[:,1])
    return out

if __name__=="__main__":
    v=np.array([[-1.,0.,0.],[1.,1.,1.],[1.,.5,1.]])
    p={"regions":{"hips":{"widthScale":1.08,"depthScale":.92}}}
    try: deform(v,p)
    except ValueError: pass
    else: raise AssertionError("review gate failed")
    out=deform(v,p,experimental=True)
    assert out.shape==v.shape and np.array_equal(out[:,1],v[:,1])
    print("Smooth envelope deformation synthetic checks passed")
