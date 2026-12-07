"""Reconstruct existing independently swept hair bundles from measured views.
Keep object identities, UV loops, material assignments and vertex-weight indices.
Fit guide curves and elliptical cross sections, not arbitrary vertex offsets.
The observed portrait masks constrain projected silhouettes; hidden depth is inferred.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
STATIONS=38
RADIAL=12
BLOCK=STATIONS*RADIAL
ANGLES=np.arange(RADIAL)*2*np.pi/RADIAL
COS=np.cos(ANGLES);SIN=np.sin(ANGLES)
def normalized(v):
    return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))
def signed(m):
    return ndi.distance_transform_edt(~m)-ndi.distance_transform_edt(m)
def fields(views,refs,visible,isolated):
    out={}
    for n,v in views.items():
        a=math.radians(v["a"])
        ref=refs[n];sd=ndi.gaussian_filter(signed(ref),.8)
        gy,gx=np.gradient(sd)
        # The full visible target and the isolated diagnostic are separate
        # signals; the latter is never treated as verified hidden geometry.
        out[n]={"axis":np.array([math.cos(a),math.sin(a),0.]),
                "direction":np.array([math.sin(a),-math.cos(a),0.]),
                "sd":sd,"gx":gx,"gy":gy,
                "edge":signed(visible[n]),"isolated_edge":signed(isolated[n]),
                "missing":ref&~visible[n]}
    return out
def valid_layout(ob,record):
    count=int(record.get("guide_count",0))
    if count<=0 or len(ob.data.vertices)!=count*BLOCK:return False
    # Do not silently assume vertex order survived mesh processing.
    for e in ob.data.edges:
        a,b=map(int,e.vertices)
        if a//BLOCK!=b//BLOCK:return False
        ia,ib=a%BLOCK,b%BLOCK
        ra,rb=ia//RADIAL,ib//RADIAL
        ka,kb=ia%RADIAL,ib%RADIAL
        if ra==rb:
            if (ka-kb)%RADIAL not in (1,RADIAL-1):return False
        elif abs(ra-rb)!=1 or ka!=kb:return False
    return True
def regional_label(part,n):
    side="left" if part.endswith("_left") else "right"
    if part.startswith("fringe"):return "fringe_"+side if n=="front" and part!="fringe_center" else None
    if part.startswith("sideburn"):return "sideburn_"+side if n=="front" else None
    if part.startswith("ear_cover"):return "ear_cover" if n==("right90" if side=="left" else "left90") else None
    if part.startswith("ear_back"):return "sideburn_"+("right" if side=="left" else "left") if n=="back" else None
    if part=="nape":return "nape" if n=="back" else None
    if part.startswith("braid"):return "braid" if n==("right90" if side=="left" else "left90") else None
    if part.startswith("crown") or part=="rear_base":return "crown" if n in ("back","left90","right90","left45") else None
    return None
def regional_fields(part,views,registration,measurements,cache):
    out={}
    for n,v in views.items():
        label=regional_label(part,n)
        if not label:continue
        key=(n,label)
        if key not in cache:
            d=measurements.get(n,{}).get(label)
            if not d:cache[key]=None;continue
            hd=registration[n];sc=float(hd["scale"]);ox,oy=hd["offset"]
            m=np.zeros((512,512),bool);factor=512/1.24/v["h"]
            for row,runs in d.get("scanline_intervals4x",[]):
                y=round(256+(row*sc+oy-v["q"]["top"]-v["h"]*.5)*factor)
                if not 0<=y<512:continue
                for lo,hi in runs:
                    x0=round(256+(lo*sc+ox-v["cx"])*factor)
                    x1=round(256+(hi*sc+ox-v["cx"])*factor)
                    if x1>=0 and x0<512:m[y,max(0,x0):min(512,x1+1)]=True
            m=ndi.binary_closing(m,iterations=2)
            if m.sum()<20:cache[key]=None;continue
            sd=ndi.gaussian_filter(signed(m),1.)
            gy,gx=np.gradient(sd)
            cache[key]=(sd,gx,gy)
        if cache[key] is not None:out[n]=cache[key]
    return out
def sample(im,x,y):
    return ndi.map_coordinates(im,[y,x],order=1,mode="nearest")
def fit_guide(ring,F,regional,trees,strength=1.):
    # Reconstruct the centerline and principal section axes from the
    # indexed 12-point rings. Preserve the longitudinal UV parameter.
    C=ring.mean(axis=1)
    U=(ring-C[:,None,:]).transpose(0,2,1)@COS*(2./RADIAL)
    V=(ring-C[:,None,:]).transpose(0,2,1)@SIN*(2./RADIAL)
    ru=np.linalg.norm(U,axis=1);rv=np.linalg.norm(V,axis=1)
    # Solve a small regularized multi-view system per ring for a guide
    # translation and two section radius changes. The equations use
    # measured signed mask residuals at actual rendered boundary pixels.
    P=C[:,None,:]+COS[None,:,None]*U[:,None,:]+SIN[None,:,None]*V[:,None,:]
    un=normalized(U);vn=normalized(V)
    basis=np.concatenate((np.broadcast_to(np.eye(3),(STATIONS,RADIAL,3,3)),
       (COS[None,:,None]*un[:,None,:])[:,:,:,None],
       (SIN[None,:,None]*vn[:,None,:])[:,:,:,None]),axis=3)
    J=[];B=[]
    for n,d in F.items():
        ax=d["axis"];x=256+(P@ax)*512/1.24;y=256+(.5-P[:,:,2])*512/1.24
        err=sample(d["sd"],x,y)
        edge=sample(d["edge"],x,y);ie=sample(d["isolated_edge"],x,y)
        w=np.maximum(np.exp(-.5*(edge/6.)**2),.30*np.exp(-.5*(ie/5.)**2))
        w*=((abs(err)<65)&(x>2)&(x<509)&(y>2)&(y<509))
        gx=sample(d["gx"],x,y);gy=sample(d["gy"],x,y)
        grad=gx[:,:,None]*ax-gy[:,:,None]*np.array([0.,0.,1.])
        j=np.einsum("src,srck->srk",grad,basis)
        sw=np.sqrt(w)
        J.append(j*sw[:,:,None]);B.append(-np.clip(err,-16,16)*1.24/512*sw)
        # Only constrain a bundle to its own observed region if a local
        # projected sample is near that region. Do not pull every lock
        # into the same source mask or infer occluded tips from it.
        if n in regional:
            sd,rx,ry=regional[n]
            er=sample(sd,x,y)
            wr=.18*(er>0)*(er<12)*np.exp(-.5*(edge/8.)**2)
            grad=sample(rx,x,y)[:,:,None]*ax-sample(ry,x,y)[:,:,None]*np.array([0.,0.,1.])
            jj=np.einsum("src,srck->srk",grad,basis)
            sr=np.sqrt(wr);J.append(jj*sr[:,:,None]);B.append(-np.clip(er,0,9)*1.24/512*sr)
    J=np.concatenate(J,axis=1);B=np.concatenate(B,axis=1)
    lhs=np.einsum("sri,srj->sij",J,J)+np.diag([2.5,2.5,2.5,4.,4.])[None,:,:]
    rhs=np.einsum("sri,sr->si",J,B)
    Q=np.linalg.solve(lhs,rhs[:,:,None])[:,:,0]
    Q=ndi.gaussian_filter1d(Q,2.,axis=0,mode="nearest")
    t=np.linspace(0,1,STATIONS)
    anchor=np.clip((t-.06)/.24,0,1);anchor=anchor*anchor*(3-2*anchor)
    Q*=anchor[:,None]*strength
    D=Q[:,:3];D*=np.minimum(1,.030/np.maximum(1e-9,np.linalg.norm(D,axis=1)))[:,None]
    C1=C+D
    r1=np.clip(ru+Q[:,3],ru*.72,np.maximum(.0005,ru*1.36))
    r2=np.clip(rv+Q[:,4],rv*.72,np.maximum(.0005,rv*1.36))
    # Parallel-transport a frame along the newly fitted spline. Retain
    # each ring's original phase so UVs and weight indices stay aligned.
    T=normalized(np.gradient(C1,axis=0))
    U1=np.empty_like(U);V1=np.empty_like(V)
    for i in range(STATIONS):
        t0=T[i]
        u=U[i]-t0*np.dot(U[i],t0)
        if np.linalg.norm(u)<1e-7:
            seed=np.array([1.,0.,0.]) if abs(t0[0])<.8 else np.array([0.,1.,0.])
            u=seed-t0*np.dot(seed,t0)
        u=normalized(u)
        v=normalized(np.cross(t0,u))
        if np.dot(v,V[i])<0:v=-v
        U1[i]=u*r1[i];V1[i]=v*r2[i]
    # Preflight every regenerated ring against head envelopes. Blend
    # toward the original complete ring (not isolated vertices) if a
    # proposal introduces a new penetration. Never detach the root.
    new=C1[:,None,:]+COS[None,:,None]*U1[:,None,:]+SIN[None,:,None]*V1[:,None,:]
    new=ring+(new-ring)*anchor[:,None,None]
    for i in range(2,STATIONS):
        if np.max(abs(new[i]-ring[i]))<1e-6:continue
        before=ring[i].copy();after=new[i].copy()
        def penetration(points,tree):
            bad=0
            for v in points:
                p=Vector(v);hit,no,_,dist=tree.find_nearest(p)
                if hit is not None and dist<=.045 and (p-hit).dot(no)<-.001:bad+=1
            return bad
        # Fast centerline distance screen skips rings far from skin.
        active=[]
        for tree in trees.values():
            h,no,_,dist=tree.find_nearest(Vector(C[i]))
            if h is not None and dist<max(ru[i],rv[i])*1.6+.065:active.append(tree)
        if not active:continue
        old=[penetration(before,tr) for tr in active]
        for factor in (1.,.5,.25,0.):
            trial=before+(after-before)*factor
            if all(penetration(trial,tr)<=k for tr,k in zip(active,old)):
                new[i]=trial;break
    # Reject folds and collapsed guide segments. A no-op is a legitimate
    # candidate, not a measured improvement.
    newC=new.mean(axis=1)
    seg=np.diff(newC,axis=0);oldseg=np.diff(C,axis=0)
    ln=np.linalg.norm(seg,axis=1);lo=np.linalg.norm(oldseg,axis=1)
    if np.any((lo>1e-5)&(ln<lo*.30)):return ring.copy()
    bend=np.sum(normalized(seg[1:])*normalized(seg[:-1]),axis=1)
    obend=np.sum(normalized(oldseg[1:])*normalized(oldseg[:-1]),axis=1)
    if np.any((bend<-.10)&(bend<obend-.20)):return ring.copy()
    return new
def propose(ob,P,record,F,regional,trees,strength):
    if not valid_layout(ob,record):return None,{"reason":"not a validated swept guide layout"}
    M=np.array(ob.matrix_world,float)
    W=P@M[:3,:3].T+M[:3,3]
    rings=W.reshape(-1,STATIONS,RADIAL,3)
    result=np.array([fit_guide(q,F,regional,trees,strength) for q in rings])
    new=(result.reshape(-1,3)-M[:3,3])@np.linalg.inv(M[:3,:3]).T
    return new,{"guide_count":len(rings),"sections_per_guide":STATIONS,"vertices_per_section":RADIAL,
        "maximum_displacement":float(np.max(np.linalg.norm(new-P,axis=1))),
        "root_displacement":float(np.max(np.linalg.norm(result[:,0]-rings[:,0],axis=2))),
        "method":"multi-view centerline and elliptical section least squares; complete sweep reconstruction",
        "uv_and_weight_indices_preserved":True}
