"""Generic dense projected hair-aperture controls with actual front-skin clearance.

The twelve smooth vertical bands on each physical fringe operate on connected
27-ring fibers, not portrait pixels. All coordinates derive from the current
anatomy; the first three root rings and every ring's cross section are preserved.
XY displacement is the observable control; depth correction is computed from the
existing skin envelope, never inferred from a single reference photo. Actual
BVH contact/self-intersection is a required independent acceptance check.
"""
import math
import numpy as np
from scipy.ndimage import maximum_filter
from semantic_face_v6 import hair_layout, check
from portrait_projection_v11 import LIB

REGISTRY = {}
BANDS=12
ROOT_RINGS=3
UNIQUE=[0,2,3,4,5,6]
NAMES=('Hair_R9_fringe_L','Hair_R9_fringe_R')
PITCH=.00035
CLEARANCE=.00045
DEPTH_LIMIT=.014
for side in 'LR':
    for i in range(BANDS):
        REGISTRY[f'{side}.edge_x_{i:02d}_m']={
            'minimum':-.022,'maximum':.022,'default':0.,'unit':'m',
            'group':f'frontal_aperture_{side}','observation':'visible_front_xy',
            'positive':'model +X','band_fraction_from_eye_to_scalp':i/(BANDS-1),
            'depth':'actual_front_skin_envelope_only'}
    REGISTRY[f'{side}.bias_x_m']={'minimum':-.028,'maximum':.028,'default':0.,'unit':'m',
        'group':f'frontal_aperture_{side}','observation':'visible_front_xy','positive':'model +X','depth':'actual_front_skin_envelope_only'}
    REGISTRY[f'{side}.tilt_x_m']={'minimum':-.024,'maximum':.024,'default':0.,'unit':'m',
        'group':f'frontal_aperture_{side}','observation':'visible_front_xy','positive':'upper/lower opposite model X','depth':'actual_front_skin_envelope_only'}

def validate(p):
    for k,v in p.items():
        s=REGISTRY.get(k)
        if s is None or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not s['minimum']<=v<=s['maximum']:
            raise ValueError('Invalid V13 hair control '+str(k))

def smoothstep(x):
    x=np.clip(x,0,1);return x*x*(3.-2.*x)

def anatomy(old):
    e=np.array([np.mean(old[n],axis=0) for n in ('Eyeball_L','Eyeball_R')])
    ipd=float(np.linalg.norm(e[0]-e[1]));eye_y=float(e[:,1].mean())
    body=old['ContinuousBody'];center=float(e[:,0].mean())
    # Scalp height measured on actual frontal head, not a target-image coordinate.
    hood=body[(body[:,1]>eye_y)&(abs(body[:,0]-center)<ipd)&(body[:,2]>float(e[:,2].mean())-.065)]
    if len(hood)<20 or not .035<ipd<.11:raise ValueError('Unsupported anatomy')
    top=float(hood[:,1].max()-.008)
    low=eye_y+.005
    if not .045<top-low<.16:raise ValueError('Unsupported frontal scalp range')
    return low,top,ipd

def shifts(a,side,p,lo,hi,ipd):
    c=a[:,:,UNIQUE].mean(2)
    y=c[:,:,1];u=np.clip((y-lo)/(hi-lo),0,1)
    knots=np.linspace(0,1,BANDS)
    # Smooth overlapping local bands (not piecewise-discontinuous vertex edits).
    w=np.exp(-.5*((u[:,:,None]-knots)/(1.10/(BANDS-1)))**2)
    w/=w.sum(-1,keepdims=True)
    vals=np.array([p.get(f'{side}.edge_x_{i:02d}_m',0.) for i in range(BANDS)])
    dx=(w@vals+p.get(f'{side}.bias_x_m',0.)+p.get(f'{side}.tilt_x_m',0.)*(2*u-1))
    # Fade below brow/eye area and on scalp crown; no root or distal hair edit.
    support=smoothstep((y-(lo-.020))/.018)
    # Operate near the actual aperture-defining inner fringe edge rather than
    # drag the whole cheekward/outer hair sheet in front of the skull.
    sg=1 if side=='L' else -1
    sy=sg*c[:,:,0]
    fit_y=np.linspace(lo-.020,hi+.012,21)
    samples=[]
    for yy in fit_y:
        ne=abs(y-yy)<=.012
        samples.append(np.quantile(sy[ne],.12) if np.any(ne) else np.nan)
    samples=np.asarray(samples)
    good=np.isfinite(samples)
    if not good.any():raise ValueError('No frontal aperture strands')
    inner=np.interp(y,fit_y[good],samples[good])
    width=.52*ipd
    boundary=1.-smoothstep((sy-inner-.003)/width)
    support*=boundary
    # Actual existing roots are protected even where their y lies in a band.
    r=np.arange(a.shape[1]);root_gate=smoothstep((r-(ROOT_RINGS-1))/6.)
    # Bounded combined local deformation. No uncontrolled sum of multiple axes.
    dx=np.clip(dx,-.037,.037)*support*root_gate[None,:]
    d=np.zeros_like(c);d[:,:,0]=dx
    d[:,:ROOT_RINGS]=0.
    return d

class FrontSkin:
    """Conservative grid of *existing triangle* front depths. 
    This is a physical clearance envelope, not a face depth predictor.
    """
    def __init__(self,body,t,lower,upper,pitch=PITCH):
        q=body[t];mn=q.min(1);mx=q.max(1)
        keep=((mx[:,0]>=lower[0])&(mn[:,0]<=upper[0])&
              (mx[:,1]>=lower[1])&(mn[:,1]<=upper[1]))
        a=np.ascontiguousarray(body,dtype=np.float64).copy()
        self.lower=np.asarray(lower,float);self.pitch=float(pitch)
        w,h=(np.ceil((np.asarray(upper)-self.lower)/pitch).astype(int)+2).tolist()
        if max(w,h)>2048:raise ValueError('Excessive envelope')
        a[:,:2]=(a[:,:2]-self.lower)/pitch
        tt=np.ascontiguousarray(t[keep],dtype=np.int32)
        dep=np.full((h,w),-np.inf,np.float64)
        ids=np.zeros((h,w),np.int32);tri=np.full((h,w),-1,np.int32);uv=np.zeros((h,w,2),np.float32)
        LIB.raster(a.ctypes.data,tt.ctypes.data,len(tt),w,h,1,dep.ctypes.data,ids.ctypes.data,tri.ctypes.data,uv.ctypes.data,False)
        # Conservative surrounding depth bound compensates discrete XY samples.
        self.depth=maximum_filter(dep,size=3,mode='constant',cval=-np.inf)
        self.h,self.w=self.depth.shape

    def query(self,p):
        xy=np.floor((p[:,:2]-self.lower)/self.pitch).astype(np.int32)
        x,y=xy.T;ok=(x>=0)&(x<self.w)&(y>=0)&(y<self.h)
        z=np.full(len(x),-np.inf);z[ok]=self.depth[y[ok],x[ok]]
        return z

def safe_rings(a,q,t,surface,margin=CLEARANCE):
    """Bound newly introduced front-surface penetration, preserving root rings.
    A previous posterior sample is not arbitrarily pulled in front of the face:
    its pre-existing envelope deficit is allowed, but newly introduced deficit
    is corrected. Coherent z translation of rings is then independently audited.
    """
    ids=t[np.min((t%189)//7,axis=1)>=ROOT_RINGS]
    # Repeat vertices and edge/midtriangle samples; all use actual triangles.
    rlo=np.min((ids%189)//7,axis=1);rhi=np.max((ids%189)//7,axis=1);fi=ids[:,0]//189
    bary=np.array([[1.,0.,0.],[0.,1.,0.],[0.,0.,1.],[.5,.5,0.],[.5,0.,.5],[0.,.5,.5],[1/3,1/3,1/3]],float)
    oldtri=a.reshape(-1,3)[ids]
    # Restrict to affected sections, but include both incident-ring triangles.
    newtri=q.reshape(-1,3)[ids];changed=np.max(abs(newtri-oldtri),axis=(1,2))>1e-7
    ids=ids[changed];fi=fi[changed];rlo=rlo[changed];rhi=rhi[changed];oldtri=oldtri[changed]
    if len(ids)==0:return q,np.zeros(a.shape[:2],float)
    oldpts=np.einsum('bk,fki->fbi',bary,oldtri).reshape(-1,3)
    old_z=surface.query(oldpts)
    allowance=np.maximum(old_z+margin-oldpts[:,2],0.)
    rr=np.arange(a.shape[1]);env=1-smoothstep(np.abs(rr[:,None]-rr[None,:])/4.)
    total=np.zeros(a.shape[:2],float)
    fi=np.repeat(fi,len(bary));rlo=np.repeat(rlo,len(bary));rhi=np.repeat(rhi,len(bary))
    for _ in range(2):
        pts=np.einsum('bk,fki->fbi',bary,q.reshape(-1,3)[ids]).reshape(-1,3)
        z=surface.query(pts)
        need=np.maximum(z+margin-pts[:,2]-allowance,0.)
        need[need<.00007]=0.
        if not np.any(need):break
        req=np.zeros_like(total)
        np.maximum.at(req,(fi,rlo),need)
        np.maximum.at(req,(fi,rhi),need)
        d=np.max(req[:,None,:]*env[None,:,:],axis=-1)
        d[:,:ROOT_RINGS]=0.
        total+=d
        if total.max()>DEPTH_LIMIT:raise ValueError('Dense hair front correction exceeds physical bound')
        q=q.copy();q[:,:,:,2]+=d[:,:,None]
    return q,total

def fields(old,triangles,profile):
    validate(profile)
    if not any(profile.values()):return {}
    lo,hi,ipd=anatomy(old)
    active={}
    for n in NAMES:
        s=n[-1]
        if not any(v for k,v in profile.items() if k.startswith(s+'.')):continue
        if n not in old:raise ValueError('Missing physical fringe '+n)
        a=hair_layout(old[n],triangles[n])
        d=shifts(a,s,profile,lo,hi,ipd);q=a+d[:,:,None,:]
        active[n]=(a,q)
    if not active:return {}
    xyz=np.concatenate([q.reshape(-1,3)[:,:2] for a,q in active.values()]+[a.reshape(-1,3)[:,:2] for a,q in active.values()])
    surface=FrontSkin(old['ContinuousBody'],triangles['ContinuousBody'],xyz.min(0)-.005,xyz.max(0)+.005)
    out={}
    for n,(a,q) in active.items():
        q,zz=safe_rings(a,q,triangles[n],surface)
        d=q.reshape(old[n].shape)-old[n]
        if np.max(abs(d))<1e-10:continue
        if np.max(abs(d.reshape(a.shape)[:,:ROOT_RINGS]))>1e-10:raise ValueError('Root motion rejected')
        if np.max(abs((q-q[:,:,0:1,:])-(a-a[:,:,0:1,:])))>1e-10:raise ValueError('Cross-section warp rejected')
        check(n,old[n],old[n]+d,triangles[n])
        out[n]=d
    return out
