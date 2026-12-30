"""V13 independent high-resolution eye profile fields, reference-free.

Nine compact longitudinal controls on each upper/lower lid per eye use the
measured physical aperture of the supplied mesh. Canthal endpoints move both
rims together; iris/pupil cap rings have independent center and radius axes.
The existing V12 lash triangle attachment method is preserved. This is a
forming API, not an assessment or fit to an image; it consumes no image/round.
"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from portrait_eyes_lips_v12 import _ap,_lash_follow,_compact
from semantic_face_v6 import smooth

REGISTRY={}
KNOTS=np.arange(1,10)/10
def _add(k,lo,hi,s,unit='m',part='lid'):
    REGISTRY[k]={'id':k,'min':lo,'max':hi,'default':0.,'group':'eye_'+s,
                 'part':part,'unit':unit,'observable':'front_xy_candidate','version':13}
for s in 'LR':
    base='v13_eye_'+s+'_'
    for lid in ('upper','lower'):
        for k in range(1,10):_add(base+lid+f'_k{k:02d}',-.00115,.00115,s)
    for corner in ('inner','outer'):
        for axis in ('dx','dy'):_add(base+corner+'_'+axis,-.0010,.0010,s,part='canthus')
    for part in ('iris','pupil'):
        for axis in ('dx','dy'):_add(base+part+'_'+axis,-.00065,.00065,s,part=part)
        for axis in ('radius_x','radius_y'):_add(base+part+'_'+axis,-.12,.12,s,'ratio_delta',part)

def validate(profile):
    p={}
    for k,v in profile.items():
        r=REGISTRY.get(k)
        if r is None or isinstance(v,bool) or not isinstance(v,(int,float,np.floating)) or not math.isfinite(v) or not r['min']<=v<=r['max']:
            raise ValueError('Invalid V13 eye control '+str(k))
        if v:p[k]=float(v)
    return p

def _spline_basis(u):
    # Cubic B-spline cardinal basis, C2 and support four knot intervals.
    # Scaling by peak (2/3) gives each control exactly its value at its center
    # before taper; independent neighbors overlap to avoid sharp mesh folds.
    q=np.abs((np.asarray(u)[...,None]-KNOTS)/.1)
    return np.where(q<1,1-1.5*q*q+.75*q*q*q,np.maximum(2-q,0)**3*.25)

def _surface(body,ap,s,values):
    x,y,z=body.T;xx,lo0,hi0=ap;span=float(np.ptp(xx))
    phys=(x-xx[0])/span;u=phys if s=='L' else 1-phys;uc=np.clip(u,0,1)
    lo=np.interp(x,xx,lo0);hi=np.interp(x,xx,hi0);mid=(lo+hi)*.5;h=np.maximum(hi-lo,1.e-7)
    # Open-rim offsets are signed global y (positive upward) in both eyes.
    # The taper forces upper/lower fields to vanish together at canthal tips.
    # The shared endpoint controls below alter tip coordinates directly.
    edge=smooth(np.minimum(uc,1-uc)/.14)*smooth(h/.0024)
    B=_spline_basis(uc)
    du=B@np.array([values.get('upper'+f'_k{k:02d}',0.) for k in range(1,10)])*edge
    dl=B@np.array([values.get('lower'+f'_k{k:02d}',0.) for k in range(1,10)])*edge
    # Map across the opening continuously. If extreme combined values would
    # cross the lids, fail closed. A sampled guard complements triangle checks.
    t=np.clip((y-lo)/np.maximum(h,.00035),0,1)
    # C1 smooth neutral slope inside skin near the two aperture boundaries.
    yblend=smooth(t)
    dist=np.maximum(np.maximum(lo-y,y-hi),0.)
    fy=1-smooth(dist/.0055)
    fx=1-smooth(np.maximum(np.maximum(xx[0]-x,x-xx[-1]),0.)/.0038)
    front=smooth((z-.111)/.014)
    mask=fx*front*fy*(x>0 if s=='L' else x<0)
    d=np.zeros_like(body)
    d[:,1]=(dl*(1-yblend)+du*yblend)*mask
    # Corner movement carries both lids in XY together. Endpoint contour
    # convergence, existing skin continuity, anatomical side isolation kept.
    for which,t0 in (('inner',0.),('outer',1.)):
        w=_compact((u-t0)/.27)*_compact((y-mid)/.0063)*fx*front*(x>0 if s=='L' else x<0)
        d[:,0]+=values.get(which+'_dx',0.)*w
        d[:,1]+=values.get(which+'_dy',0.)*w
    # Prevent an inward cap collapse even before export triangle guards.
    a=np.linspace(0.,1.,181);xq=xx[0]+(a if s=='L' else 1-a)*span
    hq=np.maximum(np.interp(xq,xx,hi0)-np.interp(xq,xx,lo0),1.e-7)
    g=smooth(np.minimum(a,1-a)/.14)*smooth(hq/.0024);bs=_spline_basis(a)
    uq=bs@np.array([values.get('upper'+f'_k{k:02d}',0.) for k in range(1,10)])*g
    lq=bs@np.array([values.get('lower'+f'_k{k:02d}',0.) for k in range(1,10)])*g
    if np.min((hq+uq-lq)/hq)<.36:raise ValueError('V13 eyelid profile crosses convergent rims')
    return d

def _cap(v,values):
    if not any(k.startswith(('iris_','pupil_')) for k in values):return np.zeros_like(v)
    if v.shape!=(276,3):raise ValueError('Unverified eye texture-cap topology')
    gland=(v.max(0)+v.min(0))*.5;half=(v.max(0)-v.min(0))*.5
    stretch=half[:2]/np.mean(half[:2])
    cp=v[200:220,:2].mean(0);ci=v[256:276,:2].mean(0)
    xy=v[:,:2];p=xy-cp;i=xy-ci
    rp=np.linalg.norm(p/stretch,axis=1);ri=np.linalg.norm(i/stretch,axis=1)
    pmax=float(rp[200:220].max());imin=float(rp[256:276].min())
    imax=float(ri[256:276].max());boundary=min(imax*1.70,.91*float(np.mean(half[:2])))
    if not .0006<pmax<imin*.9 or boundary<=imax:raise ValueError('Unresolved independent eye cap rings')
    # Exact ring boundary: the pupil support is 1 at every actual pupil
    # boundary vertex and 0 before iris. Iris is zero at pupil and 1 at its own
    # boundary vertices, then vanishes before outer sclera.
    wp=1-smooth((rp-pmax)/(imin*.96-pmax))
    wi=smooth((rp-pmax)/(imin-pmax))*(1-smooth((ri-imax)/(boundary-imax)))
    dxy=np.column_stack([values.get('pupil_dx',0.)+p[:,0]*values.get('pupil_radius_x',0.), values.get('pupil_dy',0.)+p[:,1]*values.get('pupil_radius_y',0.)])*wp[:,None]
    dxy+=np.column_stack([values.get('iris_dx',0.)+i[:,0]*values.get('iris_radius_x',0.),values.get('iris_dy',0.)+i[:,1]*values.get('iris_radius_y',0.)])*wi[:,None]
    front=(v[:,2]>gland[2]+.002)&((wp>0)|(wi>0))
    dxy=np.where(front[:,None],dxy,0.)
    # Move cap points tangentially along the supplied globe's front radial
    # section. No image derived depth. Existing nonaxisymmetric residual is
    # preserved (only add the radial-depth difference).
    r=np.linalg.norm((xy-gland[:2])/stretch,axis=1)
    rq=np.linalg.norm((xy+dxy-gland[:2])/stretch,axis=1)
    ids=np.flatnonzero(v[:,2]>gland[2]);rr=r[ids];zz=v[ids,2]
    bands=np.round(rr/.0007).astype(int);uniq=np.unique(bands)
    q=np.array([np.median(rr[bands==k]) for k in uniq]);h=np.array([np.median(zz[bands==k]) for k in uniq])
    interp=PchipInterpolator(q,h,extrapolate=False)
    dz=interp(np.clip(rq,q[0],q[-1]))-interp(np.clip(r,q[0],q[-1]))
    return np.column_stack([dxy,np.where(front,dz,0.)])

def fields(old,triangles,profile):
    p=validate(profile)
    if not p:return {}
    body=np.asarray(old['ContinuousBody']);bd=np.zeros_like(body);d={}
    for s in 'LR':
        prefix='v13_eye_'+s+'_';v={k[len(prefix):]:a for k,a in p.items() if k.startswith(prefix)}
        if not v:continue
        surf={k:a for k,a in v.items() if k.startswith(('upper_','lower_','inner_','outer_'))}
        if surf:
            dd=_surface(body,_ap(old,triangles,s),s,surf);bd+=dd
            for n in old:
                if n.startswith('Lashes_') and n.endswith('_'+s):
                    l=_lash_follow(old,triangles,n,dd)
                    if np.max(abs(l))>1e-12:d[n]=l
        n='Eyeball_'+s;dd=_cap(np.asarray(old[n]),v)
        if np.any(dd):d[n]=dd
    if np.any(bd):d['ContinuousBody']=bd
    return d
