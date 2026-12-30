"""Independent visible-front hair controls for aligned V10 profile candidates.

No portrait pixels, hidden-root estimation, or regression budget is used here.
All transforms are invertible strand-local affine maps, keeping existing
surface topology, UVs, cross-section connectivity and actual root attachment.
Visible part movement reprojects existing front-side root centers on the
actual source scalp triangles. Unobserved back/crown fibers are untouched.
"""
import math
import numpy as np
from hair_formative_v10 import sections
from semantic_face_v6 import hair_layout,check
from local_precision_v8 import Scalp
from anatomical_precision_v4 import front_z

REGISTRY={}
def define(n,lo,hi,unit,group):
    REGISTRY[n]={'minimum':lo,'maximum':hi,'default':0.,'unit':unit,'group':group,
                 'observation':'visible_front_xy','depth':'not_inferred'}

for side in ('L','R'):
    define(side+'.fringe.sweep_m',-.022,.022,'m','fringe_'+side)
    lift=.016 if side=='L' else .020
    define(side+'.fringe.lift_m',-lift,lift,'m','fringe_'+side)
    define(side+'.fringe.angle_deg',-12.,12.,'degree','fringe_'+side)
    define(side+'.fringe.forehead_open_m',-.018,.018,'m','forehead_'+side)
define('part.x_m',-.008,.008,'m','front_part')
define('part.angle_deg',-18.,18.,'degree','front_part')

FRONT_GROUPS=('Hair_R9_fringe_L','Hair_R9_fringe_R','Hair_R9_temple_L','Hair_R9_temple_R')

def validate(profile):
    for k,v in profile.items():
        if k not in REGISTRY:raise ValueError('Unknown visible hair key '+k)
        r=REGISTRY[k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r['minimum']<=v<=r['maximum']:
            raise ValueError('Out of range '+k)

def fields(old,triangles,profile):
    """Return full XYZ deltas keyed by existing affected mesh names.

    Positive sweep/open/angle moves that side's fringe outward, lift shortens
    its projected drop. Part X/angle use model-space X and Y coordinates.
    No edits or score calculation are made. Every field passes the existing
    triangle guard at the requested combined values, or is explicitly rejected.
    """
    validate(profile)
    if not any(profile.values()):return {}
    body=old['ContinuousBody'];bt=triangles['ContinuousBody']
    part_x=profile.get('part.x_m',0.);part_a=math.radians(profile.get('part.angle_deg',0.))
    scalp=Scalp(body,bt) if part_x or part_a else None
    result={}
    # Only physically near-surface front roots (existing V10 hair) are edited.
    root_sets={n:sections(hair_layout(old[n],triangles[n]))[0][:,0] for n in FRONT_GROUPS if n in old}
    front_roots=np.concatenate([r for n,r in root_sets.items() if 'fringe' in n])
    # Front-part vertical reference follows actual root geometry.
    part_y=float(np.median(front_roots[:,1]))
    for n,r in root_sets.items():
        side=n[-1];sgn=1 if side=='L' else -1
        a=hair_layout(old[n],triangles[n]);c,_,_,_=sections(a)
        q=a.copy();delta_root=np.zeros_like(r)
        if scalp is not None:
            # Visible frontal root samples only; front depth from source
            # triangles, not a guessed behind-head shape. Reject if attachment
            # distance increases, and preserve the existing submillimeter gap.
            zr=front_z(body,bt,r[:,:2])
            visible=np.isfinite(zr)&(r[:,2]>=zr-.0007)&(r[:,2]>.06)
            if np.any(visible):
                rv=r[visible];oldpoint=scalp.nearest(rv)
                dxy=part_x+math.tan(part_a)*(rv[:,1]-part_y)
                target=oldpoint+np.column_stack([dxy,np.zeros((len(rv),2))])
                newpoint=scalp.nearest(target)
                delta_root[visible]=newpoint-oldpoint
                newroot=rv+delta_root[visible]
                oldgap=np.linalg.norm(rv-oldpoint,axis=1)
                newgap=np.linalg.norm(newroot-scalp.nearest(newroot),axis=1)
                if np.max(np.abs(oldgap-newgap))>.00055:raise ValueError('Visible part attachment drift')
                # Rigid translation of a visible-root strand rather than
                # stretching its cross-section or inferring hidden follicles.
                q+=delta_root[:,None,None,:]
        if 'fringe' in n:
            s=profile.get(side+'.fringe.sweep_m',0.)
            lift=profile.get(side+'.fringe.lift_m',0.)
            angle=math.radians(sgn*profile.get(side+'.fringe.angle_deg',0.))
            opening=profile.get(side+'.fringe.forehead_open_m',0.)
            if s or lift or angle or opening:
                root=r+delta_root;drop=r[:,1]-c[:,-1,1]
                if np.min(drop)<.010:raise ValueError('Invalid frontal fringe path drop')
                # Opening targets the existing innermost edge fibers more
                # strongly than the outer curtain, independent of whole sweep.
                tips=sgn*c[:,-1,0];lo,hi=np.quantile(tips,[.05,.95])
                u=np.clip((tips-lo)/max(hi-lo,1e-6),0.,1.)
                boundary=1-u*u*(3.-2.*u)
                off=q-root[:,None,None,:]
                # Independent affine shear for lateral sweep, plus affine
                # positive vertical scale for drop. No re-tessellation or
                # per-vertex pinch; globally injective per strand.
                sh=sgn*(s+opening*boundary)/drop
                scale=1-lift/drop
                if np.min(scale)<.72 or np.max(scale)>1.28:raise ValueError('Fringe lift would collapse or over-stretch')
                off[:,:,:,0]-=off[:,:,:,1]*sh[:,None,None]
                off[:,:,:,1]*=scale[:,None,None]
                # Rotation around the fixed root in the front plane.
                x=off[:,:,:,0].copy();y=off[:,:,:,1].copy()
                off[:,:,:,0]=math.cos(angle)*x-math.sin(angle)*y
                off[:,:,:,1]=math.sin(angle)*x+math.cos(angle)*y
                q=root[:,None,None,:]+off
        d=q.reshape(old[n].shape)-old[n]
        if np.max(np.abs(d))>1e-10:
            check(n,old[n],old[n]+d,triangles[n]);result[n]=d
    if any(profile.values()) and not result:raise ValueError('No observable visible fringe response')
    return result

def _section_points(v,t,y):
    """Exact segment endpoints of triangles cut by a horizontal plane."""
    q=v[t];lo=q[:,:,1].min(1);hi=q[:,:,1].max(1);q=q[(lo<=y)&(hi>=y)]
    pts=[]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=q[:,i],q[:,j];den=b[:,1]-a[:,1]
        valid=(np.abs(den)>1e-12)&((a[:,1]-y)*(b[:,1]-y)<=0.)
        a,b,den=a[valid],b[valid],den[valid]
        if len(a):pts.append(a+(b-a)*((y-a[:,1])/den)[:,None])
    return np.concatenate(pts,axis=0) if pts else np.empty((0,3))

def traces(old,triangles):
    """Actual projected front hair/forehead boundary and part samples.

    Returns XYZ arrays for 'hair.L.inner', 'hair.R.inner', 'hair.part'.
    Hair row samples are surface/triangle intersections, filtered against
    actual body depth before selecting the inner visible edge. Invalid or
    occluded rows omitted; no hidden edge extrapolation. These points are
    orthographic geometry evidence, not rendered image similarity or occlusion
    between individual overlapping hair strands.
    """
    body=old['ContinuousBody'];bt=triangles['ContinuousBody']
    result={};part=[]
    # Sampling rows relative to head geometry: superior bound and orbit height.
    head_top=float(np.max(body[:,1]))
    eyes=np.concatenate([old[n] for n in ('Eyeball_L','Eyeball_R') if n in old])
    eye_y=float(np.max(eyes[:,1]))
    rows=np.linspace(eye_y+.007,head_top-.005,13)
    for side in ('L','R'):
        n='Hair_R9_fringe_'+side;v=old[n];t=triangles[n]
        root=sections(hair_layout(v,t))[0][:,0]
        z=front_z(body,bt,root[:,:2])
        part.extend(root[np.isfinite(z)&(root[:,2]>=z-.0007)&(root[:,2]>.06)])
        edge=[]
        for y in rows:
            p=_section_points(v,t,y)
            if not len(p):continue
            # Ignore rearward strands and triangles outside actual forehead
            # contour; visible inner boundary from foremost existing geometry.
            z=front_z(body,bt,p[:,:2]);p=p[np.isfinite(z)&(p[:,2]>=z-.00025)]
            if not len(p):continue
            # Use robust 2.5% inner-edge quantile instead of a single outlier
            # needle tip. Retain an actual sample point, not a fabricated point.
            x=p[:,0];goal=np.quantile(x,.025 if side=='L' else .975)
            edge.append(p[np.argmin(abs(x-goal))])
        result['hair.'+side+'.inner']=np.asarray(edge,dtype=float).reshape(-1,3)
    pa=np.asarray(part,dtype=float).reshape(-1,3)
    if len(pa):
        # Actual root points only. Bin visible front part by Y and choose
        # median X-nearest sample; hidden scalp/crown not used.
        result['hair.part']=np.array([g[np.argmin(abs(g[:,0]-np.median(g[:,0])))] for g in np.array_split(pa[np.argsort(pa[:,1])],9) if len(g)])
    else:result['hair.part']=np.empty((0,3))
    return result
