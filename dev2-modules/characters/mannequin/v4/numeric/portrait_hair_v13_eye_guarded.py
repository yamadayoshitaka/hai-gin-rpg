"""V13 dense frontal hair aperture with explicit physical eye-region lock.

The user-visible eye is not traded for a narrower forehead: both sides' actual
eyeball bounds fix the maximum projected eye height. Every fringe cross-section
incident to a triangle that could reach those rows is locked, independent of
reference pixels. The frontal sweep rises smoothly only above that height.
Depth correction cannot alter locked rings. Parent hair module remains intact.
"""
import numpy as np
from portrait_hair_v13 import (
    REGISTRY,ROOT_RINGS,NAMES,FrontSkin,anatomy,validate,shifts,safe_rings,smoothstep
)
from semantic_face_v6 import hair_layout,check

# Anatomical eye bbox is conservative versus visible eyelid aperture. The
# extra 1.25 mm accounts for pixel center/edge and raster overlap.
EYE_MARGIN_M=.00125
TRANSITION_M=.0125

def cutoff(old):
    return max(float(old[n][:,1].max()) for n in ('Eyeball_L','Eyeball_R'))+EYE_MARGIN_M

def lock_gate(a,ymax):
    y=a[:,:,:,1].min(2)
    # Every triangle touching the eye-band boundary has both neighboring
    # cross-sections locked. Thus moving any remaining ring cannot move
    # a triangle that intersects the protected eye rows.
    yy=np.pad(y,((0,0),(1,1)),mode='edge')
    minincident=np.minimum(np.minimum(yy[:,:-2],yy[:,1:-1]),yy[:,2:])
    gate=smoothstep((minincident-ymax)/TRANSITION_M)
    gate[:,:ROOT_RINGS]=0.
    return gate

def fields(old,triangles,profile):
    validate(profile)
    if not any(profile.values()):return {}
    lo,hi,ipd=anatomy(old);eye_y=cutoff(old)
    active={}
    for n in NAMES:
        side=n[-1]
        if not any(v for k,v in profile.items() if k.startswith(side+'.')):continue
        if n not in old:raise ValueError('Missing physical fringe '+n)
        a=hair_layout(old[n],triangles[n])
        gate=lock_gate(a,eye_y)
        d=shifts(a,side,profile,lo,hi,ipd)*gate[:,:,None]
        q=a+d[:,:,None,:]
        active[n]=(a,q,gate)
    if not active:return {}
    xyz=np.concatenate([q.reshape(-1,3)[:,:2] for a,q,g in active.values()]+[a.reshape(-1,3)[:,:2] for a,q,g in active.values()])
    surface=FrontSkin(old['ContinuousBody'],triangles['ContinuousBody'],xyz.min(0)-.005,xyz.max(0)+.005)
    out={}
    for n,(a,q,gate) in active.items():
        q,zz=safe_rings(a,q,triangles[n],surface)
        # Skin correction may propagate to adjacent rings; the eye guard is
        # stricter. Restore lock (including Z) and let exact independent BVH
        # reject any geometry for which this leaves a new contact.
        q[gate<=1e-12]=a[gate<=1e-12]
        d=q.reshape(old[n].shape)-old[n]
        if np.max(abs(d))<1e-10:continue
        if np.max(abs(d.reshape(a.shape)[gate<=1e-12]))>1e-10:raise ValueError('Protected eye/root ring motion')
        if np.max(abs((q-q[:,:,0:1,:])-(a-a[:,:,0:1,:])))>1e-10:raise ValueError('Cross section warp rejected')
        check(n,old[n],old[n]+d,triangles[n])
        out[n]=d
    return out
