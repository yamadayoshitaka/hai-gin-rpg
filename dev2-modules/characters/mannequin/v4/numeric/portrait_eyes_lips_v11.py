"""Generic front-observable numeric eye/lid/iris/pupil and lip profile fields.

Input is the existing effective neutral mesh dictionary, including connected body,
eyeballs and lashes. No portrait, no texture copied, no file output. Arrays are
metres XYZ. This module does not fit a portrait or spend a regression iteration.
Existing vertex topology is retained; final candidate must pass separate contact
and area checks. Iris/pupil UVs are fixed; the actual textured cap's physical
boundary rings are reparameterized along its own radial depth profile.
"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from anatomical_precision_v4 import aperture,front_z
from semantic_face_v6 import smooth
REGISTRY={}
def reg(k,lo,hi,group,unit='m',obs='front_xy_candidate'):
    REGISTRY[k]={'id':k,'min':lo,'max':hi,'default':0.0,'group':group,'unit':unit,'observable':obs}
for s in ('L','R'):
    base='eye_'+s+'_'
    for k,lo,hi,u in (
        ('dx',-.0035,.0035,'m'),('dy',-.0030,.0035,'m'),
        ('width',-.16,.16,'ratio_delta'),('upper',-.002,.002,'m'),('lower',-.002,.002,'m'),
        ('tilt',-.105,.105,'radian'),('inner_lift',-.0016,.0016,'m'),('outer_lift',-.0016,.0016,'m'),
        ('gaze_x',-.0015,.0015,'m'),('gaze_y',-.0015,.0015,'m'),
        ('iris_scale',-.18,.18,'ratio_delta'),('pupil_scale',-.25,.25,'ratio_delta')):
        reg(base+k,lo,hi,'eye_'+s,u,'front_texture_cap_candidate' if k.startswith(('iris','pupil','gaze')) else 'front_xy_candidate')
for k,lo,hi,u in (
    ('dx',-.0035,.0035,'m'),('dy',-.0035,.0035,'m'),('width',-.20,.20,'ratio_delta'),
    ('upper',-.002,.002,'m'),('lower',-.002,.002,'m'),('tilt',-.105,.105,'radian'),
    ('L_corner_lift',-.0017,.0017,'m'),('R_corner_lift',-.0017,.0017,'m')):
    reg('mouth_'+k,lo,hi,'mouth',u)

# One protected cache: batch finite differences commonly share the same arrays.
# Match by object identity, not mesh filename or arbitrary portrait.
_CACHE=None
def _positive_compact(t):return np.maximum(1-np.asarray(t)**2,0)**3
def _valid(profile):
    o={}
    for k,v in profile.items():
        if k not in REGISTRY:raise ValueError('unknown eye/lip profile '+k)
        r=REGISTRY[k]
        if isinstance(v,bool) or not math.isfinite(v) or not r['min']<=v<=r['max']:raise ValueError('range '+k)
        if v != 0:o[k]=float(v)
    return o

def _mouth_geometry(v,t):
    # Use actual anterior oral ray scan. Strongly closed or neutral lips may
    # expose only sparse openings. Where absent, locate the local depth valley.
    xx=np.linspace(-.027,.027,181);yy=np.linspace(1.490,1.507,221)
    xy=np.stack(np.meshgrid(xx,yy),-1).reshape(-1,2)
    zz=front_z(v,t,xy).reshape(len(yy),len(xx))
    gap=zz<.105
    cols=np.flatnonzero(gap.any(0))
    if len(cols)>=15:
        x=xx[cols]
        centers=np.array([(yy[np.flatnonzero(gap[:,i])[0]]+yy[np.flatnonzero(gap[:,i])[-1]])*.5 for i in cols])
        # Reconstruct a continuous mouth seam including closed segments.
        xr=np.linspace(x[0],x[-1],101);center=gaussian_filter1d(np.interp(xr,x,centers),1.0)
        return xr,center,'oral_aperture_and_interpolation'
    # Fully closed mouth: max depth-valley score at a local interior row, not
    # the back of the head or the broad lip-to-chin slope.
    z=np.where(np.isfinite(zz),np.maximum(zz,.120),.120)
    n=max(2,int(round(.00065/(yy[1]-yy[0]))))
    score=(z[:-2*n]+z[2*n:])*.5-z[n:-n]
    i=np.argmax(score,axis=0);a=score[i,np.arange(len(xx))]
    valid=(a>.00030)&(abs(xx)<.023)
    ii=np.flatnonzero(valid)
    if len(ii)<20:raise ValueError('unresolved mouth seam')
    mid=(xx[ii[0]]+xx[ii[-1]])*.5
    sel=ii[(xx[ii]>=mid-.023)&(xx[ii]<=mid+.023)]
    xr=np.linspace(xx[sel[0]],xx[sel[-1]],101)
    center=gaussian_filter1d(np.interp(xr,xx[sel],yy[i[sel]+n]),1.2)
    return xr,center,'connected_lip_depth_valley'

def _cache(old,triangles):
    global _CACHE
    if _CACHE is None or _CACHE['body'] is not old['ContinuousBody'] or _CACHE['bt'] is not triangles['ContinuousBody'] or any(_CACHE['eyes'][s] is not old['Eyeball_'+s] for s in ('L','R')):
        _CACHE={'body':old['ContinuousBody'],'bt':triangles['ContinuousBody'],'eyes':{s:old['Eyeball_'+s] for s in ('L','R')},'ap':{},'mouth':None}
    return _CACHE

def _ap(old,t,s):
    c=_cache(old,t)
    if s not in c['ap']:c['ap'][s]=aperture(c['body'],c['bt'],old['Eyeball_'+s],t['Eyeball_'+s])
    return c['ap'][s]
def _mouth(old,t):
    c=_cache(old,t)
    if c['mouth'] is None:c['mouth']=_mouth_geometry(c['body'],c['bt'])
    return c['mouth']

def _xy_affine(v,cx,cy,dx,dy,width,tilt):
    x=v[:,0]-cx;y=v[:,1]-cy
    co,si=np.cos(tilt),np.sin(tilt);u=x*(1+width)
    return np.column_stack((dx+co*u-si*y-x,dy+si*u+co*y-y,np.zeros(len(v))))
def _eye_field(v,ap,s,p):
    x,y,z=v.T;xx,lo,hi=ap;span=np.ptp(xx);cx=(xx[0]+xx[-1])*.5
    mid=(lo+hi)*.5;cy=float(np.interp(cx,xx,mid))
    u=(x-xx[0])/span;q=np.clip(u,0,1)
    l=np.interp(x,xx,lo);h=np.interp(x,xx,hi);m=(l+h)*.5
    wx=1-smooth(np.maximum(np.maximum(xx[0]-x,x-xx[-1]),0)/.008)
    wy=1-smooth(np.maximum(abs(y-m)-.005,0)/.008)
    front=smooth((z-.103)/.022)
    wt=wx*wy*front*(x>0 if s=='L' else x<0)
    def get(k):return p.get('eye_'+s+'_'+k,0.)
    d=_xy_affine(v,cx,cy,get('dx'),get('dy'),get('width'),get('tilt'))
    arc=np.sin(np.pi*q)**1.1
    # Upper/lower displacement independently follows the actual current aperture
    # and naturally converges to zero at the physical canthi.
    d[:,1]+=get('upper')*arc*_positive_compact((y-h)/.0055)
    d[:,1]-=get('lower')*arc*_positive_compact((y-l)/.0053)
    inner=0. if s=='L' else 1.
    for name,a in [('inner_lift',inner),('outer_lift',1-inner)]:
        d[:,1]+=get(name)*_positive_compact((u-a)/.29)*_positive_compact((y-m)/.007)
    return d*wt[:,None]

def _eye_cap(v,p,s):
    """Map physical front texture-cap rings without inventing iris geometry.
    Existing glTF Eyeball topology: 276 vertices, outlined by iris 256:276 and
    pupil 200:220 rings; centre vertex 226. All three labels are based on
    neutral texture/geometry audit. No eye image fitting or arbitrary UV changes.
    """
    def get(k):return p.get('eye_'+s+'_'+k,0.)
    if not any(get(k) for k in ('iris_scale','pupil_scale','gaze_x','gaze_y')):return np.zeros_like(v)
    if v.shape!=(276,3):raise ValueError('unsupported textured eyeball topology')
    c=(v.min(0)+v.max(0))*.5;half=(v.max(0)-v.min(0))*.5
    # Use physical central vertex XY as cap centre. Convert to elliptical
    # radial coordinates for a smooth radial warp preserving globe envelope.
    center=v[226,:2].copy();xy=v[:,:2]-center
    stretch=half[:2]/np.mean(half[:2]);r=np.linalg.norm(xy/stretch,axis=1)
    pupil=float(np.median(r[200:220]));iris=float(np.median(r[256:276]))
    boundary=min(iris*1.85,.88*float(np.mean(half[:2])))
    if not .0008<pupil<iris*.65<boundary or boundary<=iris:raise ValueError('unresolved textured rings')
    knot=np.array([0.,pupil,iris,boundary]);target=np.array([0.,pupil*(1+get('pupil_scale')),iris*(1+get('iris_scale')),boundary])
    if np.any(np.diff(target)<=0):raise ValueError('nonmonotone cap radii')
    # Front-only cap is mapped, fading to identity at the fixed sclera ring.
    nr=np.where(r<boundary,PchipInterpolator(knot,target)(np.minimum(r,boundary)),r)
    alpha=np.divide(nr,r,out=np.ones_like(r),where=r>1e-12)
    qxy=xy*alpha[:,None]
    wt=_positive_compact(r/boundary)
    qxy+=wt[:,None]*[get('gaze_x'),get('gaze_y')]
    front=(v[:,2]>c[2]+.0025)&(r<boundary)
    qxy=np.where(front[:,None],qxy,xy)
    nr2=np.linalg.norm(qxy/stretch,axis=1)
    # Restore radial depth from the actual existing cap, not an inferred
    # portrait profile. Relative residual (asymmetry/corneal contour) preserved.
    ii=np.flatnonzero(v[:,2]>c[2]);ordr=np.argsort(r[ii]);ri=r[ii][ordr];zi=v[ii,2][ordr]
    # Group close radial samples to avoid a jagged rotation-induced z field.
    bands=np.round(ri/.0007).astype(int);ids=np.unique(bands)
    bins=np.array([np.median(ri[bands==i]) for i in ids]);zs=np.array([np.median(zi[bands==i]) for i in ids])
    depth=PchipInterpolator(bins,zs,extrapolate=False)
    z0=depth(np.clip(r,bins[0],bins[-1]));z1=depth(np.clip(nr2,bins[0],bins[-1]))
    out=np.zeros_like(v);out[:,:2]=qxy-xy;out[:,2]=np.where(front,z1-z0,0)
    return out

def _mouth_field(v,mg,p):
    x,y,z=v.T;xx,mid,_=mg;cx=(xx[0]+xx[-1])*.5;half=np.ptp(xx)*.5
    cy=float(np.interp(cx,xx,mid));m=np.interp(x,xx,mid);rel=y-m
    r=np.clip(abs(x-cx)/half,0,1)
    wx=1-smooth(np.maximum(abs(x-cx)-half,0)/.010)
    wy=1-smooth(np.maximum(abs(rel)-.008,0)/.010)
    front=smooth((z-.106)/.023)
    def get(k):return p.get('mouth_'+k,0.)
    d=_xy_affine(v,cx,cy,get('dx'),get('dy'),get('width'),get('tilt'))
    belly=np.maximum(1-r*r,0)**.80
    top=(.0045+.00125*np.exp(-((r-.30)/.22)**2)-.0010*np.exp(-(r/.15)**2))*belly+.00035
    low=.0067*belly+.00025
    # Thickness controls vanish at the closed seam. Independent outer sections.
    h=np.divide(np.maximum(rel,0.),top);l=np.divide(np.maximum(-rel,0.),low)
    shapeup=smooth(h)*(1-smooth(np.maximum(h-1,0)/1.6))
    shapelow=smooth(l)*(1-smooth(np.maximum(l-1,0)/1.35))
    d[:,1]+=belly*(get('upper')*shapeup-get('lower')*shapelow)
    for k,a in [('L_corner_lift',1.),('R_corner_lift',-1.)]:
        u=(x-cx)/half
        d[:,1]+=get(k)*_positive_compact((u-a)/.34)*_positive_compact(rel/.008)
    return d*(wx*wy*front)[:,None]

def fields(old,triangles,profile):
    """Return full-size mesh XYZ displacement arrays for active keys."""
    p=_valid(profile)
    if not p:return {}
    body=np.asarray(old['ContinuousBody']);ds={}
    bdelta=np.zeros_like(body)
    for s in ('L','R'):
        q={k:v for k,v in p.items() if k.startswith('eye_'+s+'_')}
        if not q:continue
        ap=_ap(old,triangles,s);xx,lo,hi=ap
        cx=(xx[0]+xx[-1])*.5;cy=float(np.interp(cx,xx,(lo+hi)*.5))
        eye='Eyeball_'+s;ev=np.asarray(old[eye])
        dcap=_eye_cap(ev,p,s)
        dball=dcap+_xy_affine(ev+dcap,cx,cy,q.get('eye_'+s+'_dx',0),q.get('eye_'+s+'_dy',0),q.get('eye_'+s+'_width',0),q.get('eye_'+s+'_tilt',0))
        if np.any(dball):ds[eye]=dball
        bdelta+=_eye_field(body,ap,s,p)
        # Rigid each physical lash strand about its old root while following
        # the nearby lid field. Do not independently displace its tip.
        tilt=q.get('eye_'+s+'_tilt',0.)
        for n,w in old.items():
            if not n.startswith('Lashes_') or not n.endswith('_'+s):continue
            if len(w)%24:raise ValueError('unverified lash topology')
            a=np.asarray(w).reshape(-1,6,4,3);root=a[:,0].mean(1)
            droot=_eye_field(root,ap,s,p)
            off=a-root[:,None,None,:]
            if tilt:
                co,si=np.cos(tilt),np.sin(tilt);rot=off.copy()
                rot[...,0]=co*off[...,0]-si*off[...,1];rot[...,1]=si*off[...,0]+co*off[...,1]
            else:rot=off
            d=(rot-off+droot[:,None,None,:]).reshape(len(w),3)
            if np.any(d):ds[n]=d
    if any(k.startswith('mouth_') for k in p):
        bdelta+=_mouth_field(body,_mouth(old,triangles),p)
        # Whole mouth translation follows internal oral anatomy coherently.
        # Width/vermillion shaping must not scale or deform individual teeth.
        shift=np.array([p.get('mouth_dx',0.),p.get('mouth_dy',0.),0.])
        if np.any(shift):
            for n,w in old.items():
                if '_Tooth_' in n or n=='Tongue':ds[n]=np.broadcast_to(shift,w.shape).copy()
    if np.any(bdelta):ds['ContinuousBody']=bdelta
    return ds

def _depth_points(body,bt,xy,eye=None,et=None):
    z=front_z(body,bt,xy)
    if eye is not None:z=np.maximum(z,front_z(eye,et,xy))
    return np.column_stack([xy,z])
def traces(old,triangles):
    """Current 3D semantic traces, not camera or visibility-correspondence claims.
    Iris/pupil outline points include the portions hidden by lids; match only
    visible arcs in the caller. Mouth outer rim trace follows V10 designed
    cross-section; seam depth uses adjacent anterior lip surfaces if closed.
    """
    body=old['ContinuousBody'];bt=triangles['ContinuousBody'];out={}
    for s in ('L','R'):
        x,l,h=_ap(old,triangles,s);xs=np.linspace(x[0],x[-1],17)
        v=old['Eyeball_'+s];et=triangles['Eyeball_'+s];b='eye_'+s+'_'
        for k,y in [('upper_rim',h),('lower_rim',l)]:
            xy=np.column_stack([xs,np.interp(xs,x,y)])
            out[b+k]=_depth_points(body,bt,xy,v,et)
        inner=0 if s=='L' else -1;outer=-1 if s=='L' else 0
        out[b+'inner']=_depth_points(body,bt,np.array([[x[inner],(l[inner]+h[inner])*.5]]),v,et)
        out[b+'outer']=_depth_points(body,bt,np.array([[x[outer],(l[outer]+h[outer])*.5]]),v,et)
        out[b+'upper_center']=out[b+'upper_rim'][8:9]
        out[b+'lower_center']=out[b+'lower_rim'][8:9]
        if v.shape==(276,3):
            out[b+'pupil_center']=v[226:227].copy()
            out[b+'iris_outline']=v[256:276].copy()
            out[b+'pupil_outline']=v[200:220].copy()
    xx,mid,_=_mouth(old,triangles);xs=np.linspace(xx[0],xx[-1],21);m=np.interp(xs,xx,mid)
    cx=(xx[0]+xx[-1])*.5;half=np.ptp(xx)*.5;r=np.clip(abs(xs-cx)/half,0,1);belly=np.maximum(1-r*r,0)**.8
    upper=(.0045+.00125*np.exp(-((r-.30)/.22)**2)-.0010*np.exp(-(r/.15)**2))*belly+.00035
    lower=.0067*belly+.00025
    seamxy=np.column_stack([xs,m]);z=np.maximum.reduce([front_z(body,bt,seamxy),front_z(body,bt,seamxy+[0,.00022]),front_z(body,bt,seamxy-[0,.00022])])
    out['mouth_seam']=np.column_stack([seamxy,z]);out['mouth_upper_rim']=_depth_points(body,bt,np.column_stack([xs,m+upper]));out['mouth_lower_rim']=_depth_points(body,bt,np.column_stack([xs,m-lower]))
    out['mouth_left_corner']=out['mouth_seam'][-1:];out['mouth_right_corner']=out['mouth_seam'][:1]
    return out
