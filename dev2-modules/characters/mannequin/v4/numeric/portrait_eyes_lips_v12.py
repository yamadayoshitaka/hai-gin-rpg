"""V12 local forming controls, independent of V11 global eye/lip profile axes.

Reference-independent numerical fields on the supplied effective GLB mesh arrays.
Upper/lower eyelid curve knots, canthal angle/taper/extension, lid relief,
textured iris/pupil cap shape and independent pupil centre, and lip boundary
curvature are editable independently. No reference image, fitting, file writes,
new mesh topology or claim of formal similarity. Units are metres except ratio
or radian controls. Actual output needs contact/triangle and multi-view review.
"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from anatomical_precision_v4 import aperture
from portrait_eyes_lips_v11 import _mouth_geometry
from semantic_face_v6 import smooth

REGISTRY={}

def _reg(k,lo,hi,group,unit='m',obs='front_xy_candidate'):
    REGISTRY[k]={'id':k,'min':lo,'max':hi,'default':0.0,'group':group,
                 'unit':unit,'observable':obs,'version':12}

for _s in ('L','R'):
    _b='v12_eye_'+_s+'_'
    for _rim in ('upper','lower'):
        for _k in ('inner_arc','mid_arc','outer_arc'):
            _reg(_b+_rim+'_'+_k,-.00095,.00095,'eye_'+_s)
    for _c in ('inner','outer'):
        _reg(_b+_c+'_angle',-.16,.16,'eye_'+_s,'radian')
        _reg(_b+_c+'_taper',-.22,.26,'eye_'+_s,'ratio_delta')
        _reg(_b+_c+'_extension',-.00065,.00065,'eye_'+_s)
    for _k in ('upper_margin_roll','lower_margin_roll','upper_crease','tearbag_roll','tear_trough'):
        _reg(_b+_k,-.00038,.00038,'eye_'+_s,'m','depth_requires_multiview')
    for _k,_lo,_hi,_unit in (
        ('iris_oval',-.10,.10,'ratio_delta'),('pupil_oval',-.12,.12,'ratio_delta'),
        ('pupil_dx',-.00065,.00065,'m'),('pupil_dy',-.00065,.00065,'m')):
        _reg(_b+_k,_lo,_hi,'eye_'+_s,_unit,'front_texture_cap_candidate')
for _k,_lo,_hi,_u in [
    ('cupid_cleft',-.00075,.00075,'m'),('cupid_peak_L',-.00085,.00085,'m'),
    ('cupid_peak_R',-.00085,.00085,'m'),('lower_curve_center',-.00075,.00075,'m'),
    ('lower_curve_L',-.00075,.00075,'m'),('lower_curve_R',-.00075,.00075,'m'),
    ('seam_center_wave',-.00060,.00060,'m'),('corner_curl_L',-.00075,.00075,'m'),
    ('corner_curl_R',-.00075,.00075,'m'),('corner_taper_L',-.18,.20,'ratio_delta'),
    ('corner_taper_R',-.18,.20,'ratio_delta')]:
    _reg('v12_lip_'+_k,_lo,_hi,'mouth',_u)
for _k in ('upper_roll','lower_roll','commissure_depth_L','commissure_depth_R','cupid_border_depth'):
    _reg('v12_lip_'+_k,-.00038,.00038,'mouth','m','depth_requires_multiview')

_CACHE=None

def _compact(q):
    return np.maximum(1-np.asarray(q)**2,0.)**3

def _validate(profile):
    out={}
    for k,v in profile.items():
        if k not in REGISTRY:raise ValueError('Unknown V12 local axis '+str(k))
        r=REGISTRY[k]
        if isinstance(v,bool) or not isinstance(v,(int,float,np.floating)) or not math.isfinite(v) or not r['min']<=v<=r['max']:
            raise ValueError('Out of range '+k)
        if v:out[k]=float(v)
    return out

def _cache(old,triangles):
    # Same neutral arrays shared by a batch finite-difference evaluator.
    global _CACHE
    if (_CACHE is None or _CACHE['body'] is not old['ContinuousBody']
        or _CACHE['bt'] is not triangles['ContinuousBody']
        or any(_CACHE['eyes'][s] is not old['Eyeball_'+s] for s in ('L','R'))):
        _CACHE={'body':old['ContinuousBody'],'bt':triangles['ContinuousBody'],
                'eyes':{s:old['Eyeball_'+s] for s in ('L','R')},'aps':{},'mouth':None,
                'lash_bindings':{}}
    return _CACHE

def _ap(old,triangles,s):
    c=_cache(old,triangles)
    if s not in c['aps']:
        c['aps'][s]=aperture(c['body'],c['bt'],c['eyes'][s],triangles['Eyeball_'+s])
    return c['aps'][s]

def _mg(old,triangles):
    c=_cache(old,triangles)
    if c['mouth'] is None:c['mouth']=_mouth_geometry(c['body'],c['bt'])
    return c['mouth']

def _eye_field(v,ap,s,p):
    x,y,z=v.T
    xx,l0,h0=ap;span=np.ptp(xx)
    t=(x-xx[0])/span;u=t if s=='L' else 1-t;q=np.clip(u,0,1)
    lo=np.interp(x,xx,l0);hi=np.interp(x,xx,h0);mid=(lo+hi)*.5
    rel=y-mid
    fx=1-smooth(np.maximum(np.maximum(xx[0]-x,x-xx[-1]),0)/.006)
    fy=1-smooth(np.maximum(abs(rel)-.005,0)/.007)
    front=smooth((z-.104)/.021)
    local=fx*fy*front*(x>0 if s=='L' else x<0)
    base='v12_eye_'+s+'_'
    def get(k):return p.get(base+k,0.)
    d=np.zeros_like(v)
    # C2 longitudinal arc knots. Peak motion localized by actual rim distance;
    # V11 global upper/lower height remains a separate parameter.
    uarc=np.sin(np.pi*q)**1.0
    for label,knot in (('inner',.24),('mid',.50),('outer',.76)):
        knotweight=_compact((u-knot)/.31)*uarc/max(np.sin(np.pi*knot),1e-6)
        d[:,1]+=get('upper_'+label+'_arc')*knotweight*_compact((y-hi)/.0050)
        d[:,1]-=get('lower_'+label+'_arc')*knotweight*_compact((y-lo)/.0050)
    # Angle is a local shear around the physical corner, zero translation at
    # its tip. Taper changes local opening height around the actual centreline.
    # Extension is horizontal movement of the selected endpoint only.
    for label,end in (('inner',0.),('outer',1.)):
        w=_compact((u-end)/.33)*_compact(rel/.009)
        phys=xx[0] if ((end==0)==(s=='L')) else xx[-1]
        d[:,1]+=math.tan(get(label+'_angle'))*(x-phys)*w
        d[:,1]-=get(label+'_taper')*rel*w
        sign=(-1 if end==0 else 1)*(1 if s=='L' else -1)
        d[:,0]+=get(label+'_extension')*sign*_compact((u-end)/.24)*_compact(rel/.007)
    # Independent depth section shape. This is not inferred from a frontal
    # image and must be marked depth-only in any later projection solver.
    up=y-hi;down=lo-y
    a=np.sin(np.pi*q)**.85
    d[:,2]+=a*(
        get('upper_margin_roll')*_compact((up-.00065)/.0016)
        +get('lower_margin_roll')*_compact((down-.00065)/.0016)
        -get('upper_crease')*_compact((up-.0032)/.0017)
        +get('tearbag_roll')*_compact((down-.0024)/.0019)
        -get('tear_trough')*_compact((down-.0050)/.0021))
    return d*local[:,None]

def _cap_field(v,s,p):
    base='v12_eye_'+s+'_'
    def get(k):return p.get(base+k,0.)
    if not any(get(k) for k in ('iris_oval','pupil_oval','pupil_dx','pupil_dy')):return np.zeros_like(v)
    if v.shape!=(276,3):raise ValueError('Unverified eye texture-cap topology')
    # The verified installed mesh has 200:220 pupil boundary vertices,
    # 256:276 iris boundary vertices and center 226. Actual effective ring
    # dimensions are measured from the supplied neutral, including V11 changes.
    c=v[226,:2];xy=v[:,:2]-c
    globe=(v.max(0)+v.min(0))*.5;half=(v.max(0)-v.min(0))*.5
    stretch=half[:2]/np.mean(half[:2])
    r=np.linalg.norm(xy/stretch,axis=1)
    pupil=float(np.median(r[200:220]));iris=float(np.median(r[256:276]))
    pupil_max=float(np.max(r[200:220]));iris_min=float(np.min(r[256:276]))
    if not .0006<pupil<iris*.78 or pupil_max>=iris_min*.92:raise ValueError('Unresolved iris/pupil rings')
    boundary=min(iris*1.82,.88*float(np.mean(half[:2])))
    if boundary<=iris:raise ValueError('Unresolved scleral outer support')
    # Independent pupil deformation vanishes before the iris ring. Iris
    # ovality is zero at the pupil and scleral boundary.
    wp=1-smooth((r-pupil*.90)/(iris_min*.98-pupil*.90))
    wi=smooth((r-pupil_max)/(iris-pupil_max))*(1-smooth((r-iris)/(boundary-iris)))
    q=xy.copy()
    q[:,0]+=xy[:,0]*(get('iris_oval')*wi+get('pupil_oval')*wp)+get('pupil_dx')*wp
    q[:,1]-=xy[:,1]*(get('iris_oval')*wi+get('pupil_oval')*wp)-get('pupil_dy')*wp
    front=(v[:,2]>globe[2]+.002)&(r<boundary)
    q=np.where(front[:,None],q,xy)
    rq=np.linalg.norm(q/stretch,axis=1)
    # Restore the existing eye's radial surface depth along the redistributed
    # textured cap. No inferred portrait depth or independent fake iris mesh.
    ii=np.flatnonzero(v[:,2]>globe[2]);idx=ii[np.argsort(r[ii])]
    rr=r[idx];zz=v[idx,2];bands=np.round(rr/.00075).astype(int)
    uniq=np.unique(bands);b=np.array([np.median(rr[bands==k]) for k in uniq]);h=np.array([np.median(zz[bands==k]) for k in uniq])
    interp=PchipInterpolator(b,h,extrapolate=False)
    dz=interp(np.clip(rq,b[0],b[-1]))-interp(np.clip(r,b[0],b[-1]))
    out=np.column_stack([q-xy,np.where(front,dz,0.)])
    return out

def _lip_field(v,mg,p):
    x,y,z=v.T;xx,cy,_=mg;cx=(xx[0]+xx[-1])*.5;half=np.ptp(xx)*.5
    u=(x-cx)/half;r=np.clip(abs(u),0,1);mid=np.interp(x,xx,cy);rel=y-mid
    belly=np.maximum(1-r*r,0.)**.8
    fx=1-smooth(np.maximum(abs(x-cx)-half,0)/.006)
    fy=1-smooth(np.maximum(abs(rel)-.009,0)/.006)
    front=smooth((z-.107)/.023)
    wt=fx*fy*front
    def get(k):return p.get('v12_lip_'+k,0.)
    # Same connected labial cross-section family as V10. Local profile knots
    # control the crest, not the seam or whole lip thickness.
    top=(.0045+.00125*np.exp(-((r-.30)/.22)**2)-.001*np.exp(-(r/.15)**2))*belly+.00035
    low=.0067*belly+.00025
    up=_compact((rel-top)/.0031)*smooth(np.maximum(rel,0)/.0018)
    down=_compact((rel+low)/.0031)*smooth(np.maximum(-rel,0)/.0018)
    d=np.zeros_like(v)
    d[:,1]+=up*belly*(-get('cupid_cleft')*_compact(u/.23)
        +get('cupid_peak_L')*_compact((u-.31)/.32)+get('cupid_peak_R')*_compact((u+.31)/.32))
    d[:,1]-=down*belly*(get('lower_curve_center')*_compact(u/.33)
        +get('lower_curve_L')*_compact((u-.42)/.37)+get('lower_curve_R')*_compact((u+.42)/.37))
    # Same displacement above/below a closed labial seam near its center;
    # avoids opening the lip gap solely by an independent rim shift.
    seam=1-smooth(np.maximum(abs(rel)-.0011,0)/.006)
    d[:,1]+=get('seam_center_wave')*_compact(u/.47)*seam
    for s,a in (('L',1.),('R',-1.)):
        # Curl bends the near-corner curve without translating the terminal
        # commissure vertex, unlike V11 global corner lift.
        near=(u*a-.62)/.38
        curl=np.sin(np.pi*np.clip(near,0,1))**2*((near>0)&(near<1))
        d[:,1]+=get('corner_curl_'+s)*curl*seam
        # Corner thickness/taper vanishes in the near-contact band; small
        # connected triangles across the oral shell are not collapsed.
        taper=_compact((u-a)/.38)*smooth(np.maximum(abs(rel)-.0008,0)/.0018)
        d[:,1]-=get('corner_taper_'+s)*rel*taper*_compact(rel/.011)
        d[:,2]-=get('commissure_depth_'+s)*_compact((u-a)/.25)*_compact(rel/.0027)
    d[:,2]+=belly*(get('upper_roll')*_compact((rel-top*.50)/.0021)
        +get('lower_roll')*_compact((rel+low*.52)/.0023)
        -get('cupid_border_depth')*_compact(u/.57)*_compact((rel-top)/.0015)*smooth(np.maximum(rel,0)/.0015))
    return d*wt[:,None]

def _closest_triangle_bindings(body,triangles,roots):
    """Exact closest material coordinate on a nondegenerate body triangle.

    Start with nearby centroids, then use each triangle's bounding sphere to
    examine every candidate that could be nearer. Test its plane interior
    and all three edges. These are actual triangle barycentrics, not a
    nearest-vertex approximation or a ray through a possibly open eyelid.
    """
    t=np.asarray(triangles);tri=np.asarray(body)[t]
    centers=tri.mean(1);radii=np.linalg.norm(tri-centers[:,None,:],axis=2).max(1)
    valid_area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-14
    if not valid_area.any():raise ValueError('No nondegenerate attachment surface')
    valid_ids=np.flatnonzero(valid_area);tree=cKDTree(centers[valid_ids]);k=min(64,len(valid_ids))
    _,near=tree.query(roots,k=k);near=valid_ids[near]
    out_i=[];out_w=[]
    def closest(p,row):
        a=tri[row];ab=a[:,1]-a[:,0];ac=a[:,2]-a[:,0];ap=p-a[:,0]
        aa=np.sum(ab*ab,axis=1);bb=np.sum(ac*ac,axis=1);cc=np.sum(ab*ac,axis=1)
        ad=np.sum(ap*ab,axis=1);bd=np.sum(ap*ac,axis=1);den=aa*bb-cc*cc
        v=np.divide(bb*ad-cc*bd,den,out=np.zeros_like(den),where=den>1e-24)
        w=np.divide(aa*bd-cc*ad,den,out=np.zeros_like(den),where=den>1e-24)
        weights=[np.column_stack([1-v-w,v,w])]
        valids=[(den>1e-24)&(v>=0)&(w>=0)&(v+w<=1)]
        for u,j in ((0,1),(1,2),(2,0)):
            seg=a[:,j]-a[:,u];ls=np.sum(seg*seg,axis=1)
            q=np.divide(np.sum((p-a[:,u])*seg,axis=1),ls,out=np.zeros(len(a)),where=ls>1e-24)
            q=np.clip(q,0,1);ww=np.zeros((len(a),3));ww[:,u]=1-q;ww[:,j]=q
            weights.append(ww);valids.append(np.ones(len(a),bool))
        ws=np.stack(weights,axis=1);points=np.einsum('ijk,ikl->ijl',ws,a)
        dist=np.sum((points-p)**2,axis=2);dist=np.where(np.stack(valids,axis=1),dist,np.inf)
        i,j=np.unravel_index(np.argmin(dist),dist.shape)
        return row[i],ws[i,j],float(np.sqrt(dist[i,j]))
    for p,row in zip(roots,near):
        i,w,best=closest(p,np.asarray(row).reshape(-1))
        # If lower bound is above the best actual distance, this triangle
        # cannot be nearer. The rest are all checked exactly.
        candidate=np.flatnonzero(valid_area&(np.linalg.norm(centers-p,axis=1)-radii<=best+1e-9))
        ii,ww,dd=closest(p,candidate)
        if dd<=best:i,w=ii,ww
        out_i.append(t[i]);out_w.append(w)
    return np.array(out_i),np.array(out_w)


def _normal_rotation(old_tri,new_tri):
    a=np.cross(old_tri[:,1]-old_tri[:,0],old_tri[:,2]-old_tri[:,0])
    b=np.cross(new_tri[:,1]-new_tri[:,0],new_tri[:,2]-new_tri[:,0])
    al=np.linalg.norm(a,axis=1);bl=np.linalg.norm(b,axis=1)
    if np.any(al<1e-14) or np.any(bl<1e-14):raise ValueError('Degenerate lash attachment triangle')
    a/=al[:,None];b/=bl[:,None];v=np.cross(a,b);c=np.sum(a*b,axis=1)
    if np.any(c<=0):raise ValueError('Reversed lash attachment triangle')
    K=np.zeros((len(a),3,3))
    K[:,0,1]=-v[:,2];K[:,0,2]=v[:,1];K[:,1,0]=v[:,2]
    K[:,1,2]=-v[:,0];K[:,2,0]=-v[:,1];K[:,2,1]=v[:,0]
    return np.eye(3)+K+(K@K)/(1+c)[:,None,None]

def _lash_binding(old,triangles,n):
    c=_cache(old,triangles)
    v=old[n]
    rec=c['lash_bindings'].get(n)
    if rec is None or rec[0] is not v:
        if len(v)%24:raise ValueError('Unverified lash topology')
        roots=np.asarray(v).reshape(-1,6,4,3)[:,0].mean(1)
        ids,w=_closest_triangle_bindings(c['body'],c['bt'],roots)
        rec=(v,ids,w)
        c['lash_bindings'][n]=rec
    return rec[1:]

def _lash_follow(old,triangles,n,body_delta):
    """Rigid strands follow their exact old triangle material coordinate.

    Preserve signed normal offset/length/section, including any pre-existing
    offset in the supplied fixture; no extra baseline alteration.
    """
    v=old[n];a=np.asarray(v).reshape(-1,6,4,3)
    ids,w=_lash_binding(old,triangles,n);b=old['ContinuousBody'][ids]
    q=b+body_delta[ids]
    cp=np.einsum('ij,ijk->ik',w,b);cq=np.einsum('ij,ijk->ik',w,q)
    R=_normal_rotation(b,q)
    new=cq[:,None,None,:]+np.einsum('fij,frkj->frki',R,a-cp[:,None,None,:])
    return new.reshape(v.shape)-v

def fields(old,triangles,profile):
    """Return independent full-size XYZ deltas for active V12 profile axes."""
    p=_validate(profile)
    if not p:return {}
    d={};body=np.asarray(old['ContinuousBody']);bd=np.zeros_like(body)
    for s in ('L','R'):
        prefix='v12_eye_'+s+'_'
        ps={k:v for k,v in p.items() if k.startswith(prefix)}
        if not ps:continue
        surface={k:v for k,v in ps.items() if k[len(prefix):] not in ('iris_oval','pupil_oval','pupil_dx','pupil_dy')}
        if surface:
            ap=_ap(old,triangles,s);eye_bd=_eye_field(body,ap,s,surface);bd+=eye_bd
            # Physical nearest-triangle barycentric attachment plus normal
            # rotation, not an independently approximated root field.
            for n,v in old.items():
                if not n.startswith('Lashes_') or not n.endswith('_'+s):continue
                dd=_lash_follow(old,triangles,n,eye_bd)
                if np.max(np.abs(dd))>1e-12:d[n]=dd
        n='Eyeball_'+s;cap=_cap_field(np.asarray(old[n]),s,ps)
        if np.any(cap):d[n]=cap
    if any(k.startswith('v12_lip_') for k in p):bd+=_lip_field(body,_mg(old,triangles),p)
    if np.any(bd):d['ContinuousBody']=bd
    return d
