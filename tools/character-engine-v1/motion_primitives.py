"""Deterministic motion primitives for later rig integration (not a complete rig).
Input phoneme timing must come from a verified audio aligner, never fabricated from text.
"""
import numpy as np
VOWELS={'a':'mouthA','i':'mouthI','u':'mouthU','e':'mouthE','o':'mouthO'}
CLOSED={'m','p','b','cl','pau','sil'}
# Jaw/lip targets only; tongue/teeth and pitch require a real rig and aligner.
def viseme(phoneme):
    p=phoneme.strip()
    if p in ('A','I','U','E','O'):return {VOWELS[p.lower()]:.35}
    if p in VOWELS:return {VOWELS[p]:1.0}
    if p in CLOSED:return {'mouthClosed':1.0}
    if p in ('f','v'):return {'mouthFV':1.0}
    if p in ('s','sh','z','j','ch','ts'):return {'mouthNarrow':.65}
    if p in ('t','d','n','r','k','g','h','hy','ky','gy','ny','ry','y','w','N'):return {'jawOpen':.2}
    raise ValueError('unknown phoneme '+p)
def timeline(phonemes,fps=60,blend_s=.035):
    if not (20<=fps<=240 and 0<=blend_s<=.1):raise ValueError('invalid time settings')
    prior=0.;segments=[]
    for p in phonemes:
        a,b=float(p['start_s']),float(p['end_s'])
        if not (np.isfinite(a) and np.isfinite(b) and b>a>=prior):raise ValueError('invalid or overlapping timing')
        if a>prior:segments.append((prior,a,{'mouthClosed':1.}))
        segments.append((a,b,viseme(p['phoneme'])));prior=b
    if not segments:return []
    keys=sorted({'mouthClosed'}|{k for _,_,v in segments for k in v})
    end=segments[-1][1];frames=[]
    index=0
    for t in np.unique(np.r_[np.arange(0,end,1/fps),end]):
        while index<len(segments)-1 and t>=segments[index][1]:index+=1
        a,b,v=segments[index];w=dict(v)
        if index>0 and blend_s and t<a+blend_s:
            r=min(1.,(t-a)/blend_s);old=segments[index-1][2];w={k:(1-r)*old.get(k,0)+r*v.get(k,0) for k in keys}
        if t==end:w={'mouthClosed':1.}
        frames.append({'t_s':round(float(t),6),'weights':{k:round(float(w.get(k,0)),6) for k in keys}})
    return frames
def total_mass(body_mass_kg,parts):
    """Body mass includes intrinsic body regions; only external equipment adds mass."""
    if not np.isfinite(body_mass_kg) or body_mass_kg<=0:raise ValueError('invalid body mass')
    seen=set();extra=0.;intrinsic=0.
    for p in parts:
        if p['id'] in seen:raise ValueError('duplicate mass ID')
        seen.add(p['id']);m=float(p['mass_kg'])
        if not np.isfinite(m) or m<0:raise ValueError('invalid mass')
        kind=p['mass_role']
        if kind=='external':extra+=m
        elif kind=='included_in_body':intrinsic+=m
        else:raise ValueError('undefined mass role')
    if intrinsic>body_mass_kg+1e-6:raise ValueError('intrinsic mass exceeds body mass')
    return body_mass_kg+extra
def chain_step(pos,prev,root,rest,dt=1/120,damping=.12,gravity=(0,0,-9.81),wind=(0,0,0),spheres=(),iterations=12):
    """Fixed step position-based chain. Spheres in world space. Root pinned.
    Lengths (m), gravity (m/s²), collision proxies; bending/twist/cloth remain separate work.
    """
    p=np.array(pos,float).copy();old=np.array(prev,float);rest=np.array(rest,float)
    if p.ndim!=2 or p.shape[1]!=3 or p.shape!=old.shape or len(rest)!=len(p)-1 or len(rest)<1 or not (0<dt<=1/30) or np.any(rest<=0) or not 0<=damping<=1:raise ValueError('invalid chain')
    if not np.isfinite(p).all() or not np.isfinite(old).all() or not np.isfinite(rest).all():raise ValueError('nonfinite chain')
    q=p+(p-old)*(1-damping)+dt**2*(np.array(gravity)+np.array(wind))
    root=np.array(root,float)
    for _ in range(iterations):
        q[0]=root
        for i,r in enumerate(rest):
            d=q[i+1]-q[i];length=np.linalg.norm(d)
            direction=d/length if length>=1e-10 else np.array([0.,0.,-1.])
            correction=(length-r)*direction
            if i==0:q[i+1]-=correction
            else:q[i]+=correction*.5;q[i+1]-=correction*.5
        for c,r in spheres:
            c=np.asarray(c,float)
            if r<=0:raise ValueError('invalid collider')
            for i in range(1,len(q)):
                d=q[i]-c;length=np.linalg.norm(d)
                if length<r:q[i]=c+(d/length if length>1e-9 else np.array([1.,0.,0.]))*r
    q[0]=root
    if not np.isfinite(q).all():raise ValueError('physical divergence')
    residual=np.abs(np.linalg.norm(np.diff(q,axis=0),axis=1)-rest)
    return q,p,{'max_length_error_m':float(residual.max()),'max_sphere_penetration_m':max([max(0.,float(r-np.linalg.norm(v-np.array(c)))) for c,r in spheres for v in q[1:]] or [0.])}
