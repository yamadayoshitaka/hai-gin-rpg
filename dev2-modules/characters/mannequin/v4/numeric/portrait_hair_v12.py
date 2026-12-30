"""Reference-independent, actual-surface-safe frontal hair centerline controls.

No original image, fitted depth, or regression budget is used here. Existing
closed ring cross-sections and root rings are preserved by coherent translations
of each ring. Actual nearest skin triangles provide a local anterior-face
clearance envelope for altered frontal fringe/temple strands. This is not a
general inter-strand, posterior hair, or pose collision certificate.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
from hair_formative_v10 import sections
from semantic_face_v6 import hair_layout,check

REGISTRY={}
def define(k,lo,hi,unit,group):
    REGISTRY[k]={'minimum':lo,'maximum':hi,'default':0.,'unit':unit,'group':group,
                 'observation':'visible_front_xy' if unit!='ratio' else 'anatomical_safety_only',
                 'depth':'actual_skin_clearance_only_no_portrait_depth'}
for s in ('L','R'):
    define(s+'.fringe.sweep_m',-.012,.012,'m','fringe_'+s)
    define(s+'.fringe.angle_deg',-7.,7.,'degree','fringe_'+s)
    define(s+'.fringe.length_m',-.012,.012,'m','fringe_'+s)
    define(s+'.fringe.curve_m',-.008,.008,'m','fringe_'+s)
    define(s+'.fringe.split_m',-.009,.009,'m','fringe_'+s)
    define(s+'.fringe.clearance_repair',0.,1.,'ratio','fringe_'+s)
    define(s+'.temple.clearance_repair',0.,1.,'ratio','temple_'+s)
ROOT_RINGS=3
MARGIN=.00060
MAX_DEPTH_CORRECTION=.022
NAMES=('Hair_R9_fringe_L','Hair_R9_fringe_R','Hair_R9_temple_L','Hair_R9_temple_R')

def validate(profile):
    for k,v in profile.items():
        if k not in REGISTRY:raise ValueError('Unknown V12 hair key '+k)
        r=REGISTRY[k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r['minimum']<=v<=r['maximum']:
            raise ValueError('Out of range '+k)

class SkinSurface:
    """Actual local skin triangles with nearest-point/normal queries.

    K nearest triangle-centroid candidates are evaluated by exact point-to-
    triangle projection. Signed distance is a local geometric safety proxy;
    independent BVH audit, not this proxy alone, certifies sampled contacts.
    """
    def __init__(self,body,t,lo,hi):
        q=body[t];mn=q.min(1);mx=q.max(1)
        keep=((mx>=lo-.025)&(mn<=hi+.025)).all(1)
        q=q[keep];a=q[:,1]-q[:,0];b=q[:,2]-q[:,0];cross=np.cross(a,b)
        length=np.linalg.norm(cross,axis=1);ok=length>1e-12
        self.tri=q[ok];self.norm=cross[ok]/length[ok,None]
        self.tree=cKDTree(self.tri.mean(1))
    def query(self,points):
        d=[];n=[];k=min(24,len(self.tri))
        for points in np.array_split(points,max(1,int(np.ceil(len(points)/1800)))):
            if not len(points):continue
            _,idx=self.tree.query(points,k=k);idx=np.asarray(idx).reshape(len(points),k)
            t=self.tri[idx];a,b,c=t[:,:,0],t[:,:,1],t[:,:,2];q=points[:,None,:]
            u=b-a;v=c-a;r=q-a;uu=(u*u).sum(-1);vv=(v*v).sum(-1);uv=(u*v).sum(-1)
            ru=(r*u).sum(-1);rv=(r*v).sum(-1);den=uu*vv-uv*uv;valid=den>1e-20
            su=(ru*vv-rv*uv)/np.where(valid,den,1);sv=(rv*uu-ru*uv)/np.where(valid,den,1)
            plane=a+su[...,None]*u+sv[...,None]*v
            cp=[plane];ds=[np.where(valid&(su>=0)&(sv>=0)&(su+sv<=1),((plane-q)**2).sum(-1),np.inf)]
            for start,end in ((a,b),(b,c),(c,a)):
                e=end-start;l=np.clip(((q-start)*e).sum(-1)/np.maximum((e*e).sum(-1),1e-20),0.,1.)
                point=start+l[...,None]*e;cp.append(point);ds.append(((point-q)**2).sum(-1))
            D=np.stack(ds,axis=2);P=np.stack(cp,axis=2)
            i,j=np.unravel_index(D.reshape(len(points),-1).argmin(1),(k,4))
            close=P[np.arange(len(points)),i,j];norm=self.norm[idx[np.arange(len(points)),i]]
            delta=points-close;dist=np.linalg.norm(delta,axis=1);sign=np.where((delta*norm).sum(1)>=0,1.,-1.)
            grad=np.where((dist>1e-10)[:,None],delta*sign[:,None]/np.maximum(dist[:,None],1e-10),norm)
            d.append(sign*dist);n.append(grad)
        return (np.concatenate(d),np.concatenate(n)) if d else (np.empty(0),np.empty((0,3)))

def curve_shape(a,side,profile):
    """Translate full connected cross sections along smooth centerline offsets."""
    c,_,_,_=sections(a);sgn=1. if side=='L' else -1.
    p=lambda k:profile.get(side+'.fringe.'+k,0.)
    u=np.clip((np.arange(27)-ROOT_RINGS+1)/(27-ROOT_RINGS),0.,1.)
    f=u*u*(3.-2.*u);b=np.sin(np.pi*u)**2
    d=np.zeros_like(c)
    tips=sgn*c[:,-1,0];lo,hi=np.quantile(tips,[.05,.95])
    t=np.clip((tips-lo)/max(hi-lo,1e-6),0.,1.);boundary=1.-t*t*(3.-2.*t)
    d[:,:,0]+=sgn*(p('sweep_m')+p('split_m')*boundary)[:,None]*f if p('split_m') else sgn*p('sweep_m')*f
    d[:,:,0]+=sgn*p('curve_m')*b
    d[:,:,1]-=p('length_m')*f
    ang=math.radians(sgn*p('angle_deg'))
    if ang:
        off=c-c[:,0:1,:];x=off[:,:,0];y=off[:,:,1]
        d[:,:,0]+=(math.cos(ang)*x-math.sin(ang)*y-x)*f
        d[:,:,1]+=(math.sin(ang)*x+math.cos(ang)*y-y)*f
    d[:,:ROOT_RINGS]=0.
    return a+d[:,:,None,:]

def ring_clearance(q,t,surface,amount=1.):
    """Move full distal ring sections according to actual local surface normals.

    Use ring and triangle barycentric samples, signed closest-point distances
    and a smooth adjacent-ring envelope. A second pass corrects the moved
    samples. No guessed original/photo depth. Existing hidden hair untouched.
    """
    ids=t[(np.min((t%189)//7,axis=1)>=ROOT_RINGS)]
    fiber=ids[:,0]//189
    rlo=np.min((ids%189)//7,axis=1);rhi=np.max((ids%189)//7,axis=1)
    rr=np.arange(27);dist=np.abs(rr[:,None]-rr[None,:]);u=np.clip(dist/4.,0.,1.)
    env=1.-u*u*(3.-2.*u)
    out=q.copy();total=np.zeros((len(q),27,3))
    bary=np.array([[1.,0.,0.],[0.,1.,0.],[0.,0.,1.],[.5,.5,0.],[0.,.5,.5],[.5,0.,.5],[1/3,1/3,1/3]])
    for _ in range(3):
        centers=out[:,:,[0,2,3,4,5,6]].mean(2)
        dist_center,norm_center=surface.query(centers.reshape(-1,3));dist_center=dist_center.reshape(-1,27)
        nr=norm_center.reshape(-1,27,3)
        # Coherent outward support at neighboring rings. Do not fold sharply
        # toward a different side of the head to clear one sample.
        nr=(nr+np.pad(nr,((0,0),(1,0),(0,0)),mode='edge')[:,:-1]+np.pad(nr,((0,0),(0,1),(0,0)),mode='edge')[:,1:])
        nr/=np.maximum(np.linalg.norm(nr,axis=-1,keepdims=True),1e-12)
        # Bound candidate triangle samples by their ring center distance and
        # center-to-vertex radius, including full triangle edge length.
        points=out.reshape(-1,3)[ids]
        ci=centers[fiber,rlo];cj=centers[fiber,rhi]
        extent=np.maximum(np.linalg.norm(points-ci[:,None,:],axis=-1).max(1),np.linalg.norm(points-cj[:,None,:],axis=-1).max(1))
        near=np.minimum(dist_center[fiber,rlo],dist_center[fiber,rhi])<=extent+MARGIN+.001
        if not np.any(near):break
        tri=points[near];fi=fiber[near];r0=rlo[near];r1=rhi[near]
        samples=np.einsum('bk,fki->fbi',bary,tri).reshape(-1,3)
        # Weld repeated triangle-edge/vertex samples for the query only;
        # preserve all original incidences when distributing ring constraints.
        unique,inv=np.unique(samples,axis=0,return_inverse=True)
        ud,un=surface.query(unique)
        ds,ns=ud[inv],un[inv]
        need=np.maximum(0.,MARGIN-ds);push=need>1e-6
        if not np.any(push):break
        fi=np.repeat(fi,len(bary))[push];r0=np.repeat(r0,len(bary))[push];r1=np.repeat(r1,len(bary))[push]
        ns=ns[push];need=need[push]
        req=np.zeros((len(out),27))
        for r in (r0,r1):
            dot=np.sum(ns*nr[fi,r],axis=1)
            # A non-aligned correction direction indicates a complicated
            # intersection not covered by this local envelope. Fail closed.
            if np.min(dot)<.22:raise ValueError('Ambiguous actual skin correction direction')
            np.maximum.at(req,(fi,r),need/np.maximum(dot,.22))
        scalar=np.max(req[:,None,:]*env[None,:,:],axis=-1)
        vec=nr*scalar[:,:,None];vec[:,:ROOT_RINGS]=0.
        total+=vec
        if np.linalg.norm(total,axis=-1).max()>MAX_DEPTH_CORRECTION:raise ValueError('Actual skin correction exceeds bounded range')
        out+=vec[:,:,None,:]
    # Partial standalone safety adjustment follows the exact same calculated
    # field; automatic active shape profiles always request full clearance.
    return q+(out-q)*amount,total*amount

def fields(old,triangles,profile):
    validate(profile)
    if not any(profile.values()):return {}
    active={};moved={}
    for n in NAMES:
        if n not in old:continue
        side=n[-1]
        fr='fringe' in n;stem=side+('.fringe.' if fr else '.temple.')
        repair=profile.get(stem+'clearance_repair',0.)
        shape=fr and any(profile.get(stem+k,0.) for k in ('sweep_m','angle_deg','length_m','curve_m','split_m'))
        if not repair and not shape:continue
        a=hair_layout(old[n],triangles[n]);q=curve_shape(a,side,profile) if shape else a.copy()
        active[n]=(q,1. if shape else repair)
    if not active:raise ValueError('Requested hair control has no existing physical part')
    xyz=np.concatenate([a.reshape(-1,3) for a,_ in active.values()])
    bound=SkinSurface(old['ContinuousBody'],triangles['ContinuousBody'],xyz.min(0),xyz.max(0))
    for n,(q,amount) in active.items():
        q,s=ring_clearance(q,triangles[n],bound,amount)
        d=q.reshape(old[n].shape)-old[n]
        if np.max(np.abs(d))>1e-10:
            check(n,old[n],old[n]+d,triangles[n])
            if np.max(np.abs(d.reshape(-1,27,7,3)[:,:ROOT_RINGS]))>1e-10:raise ValueError('Root motion rejected')
            moved[n]=d
    # A requested standalone repair can legitimately be a zero response when
    # actual skin clearance already meets the requirement.
    return moved
