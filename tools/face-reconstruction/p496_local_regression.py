"""P496 local independent source-only regression.
Acceptance is based on actual Blender mesh ray intersections.
No head, ears, or face mesh participates in these objectives.
"""
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from PIL import Image
from p494_regression import build,mask_cast,mat_for,rays_for,iou
import bpy

def combine(cache,data):
    return {n:np.logical_or.reduce([p[n] for p in cache.values()]) for n in data}
def score(p,data,access=False):
    vals=[iou(p[n],v[4 if access else 3]) for n,v in data.items() if not access or v[4].any()]
    return float(np.mean(vals))
def center_of(obs):
    return np.mean([tuple(ob.matrix_world@ob.data.vertices[i].co) for ob in obs for i in range(0,len(ob.data.vertices),max(1,len(ob.data.vertices)//80))],axis=0)

def ribbon_parts(access,views,ray,A):
    data=rays_for(views,ray,4)
    groups={}
    for ob in access:
        name=ob.name
        key=next((k for k in ("bow_left","bow_right","tail_left","tail_right") if k in name),"clasp")
        groups.setdefault(key,[]).append(ob)
    assert all(k in groups for k in ("bow_left","bow_right","tail_left","tail_right","clasp"))
    cache={};states={}
    for k,obs in groups.items():
        tr=build(obs);c=center_of(obs);s=np.ones(3);d=np.zeros(3)
        states[k]=(tr,c,s,d);cache[k]=mask_cast(tr,data,s,d,c,1.)
    base=score(combine(cache,data),data,True);log=[]
    # Separate left/right loops and tails, with their matching gold
    # trim. Preserve the component meshes; accept only measured gain.
    for round0 in range(3):
        for k,obs in groups.items():
            tr,c,s,d=states[k];before=score(combine(cache,data),data,True);best=before
            winner=(s,d,cache[k]);other=combine({a:b for a,b in cache.items() if a!=k},data)
            step=[.038,.019,.008][round0]
            props=[]
            for ax in range(3):
                for sign in (-1,1):
                    q=d.copy();q[ax]+=sign*step;props.append((s.copy(),q))
                    q=s.copy();q[ax]+=sign*step*(9 if ax==1 else 4);props.append((q,d.copy()))
            # Width in depth matters especially for the bow and folded
            # fabric. Permit bounded depth scale independent of x/z.
            for ss,dd in props:
                if np.max(abs(dd))>.07 or np.min(ss)<.72 or np.max(ss)>1.85:continue
                pred=mask_cast(tr,data,ss,dd,c,1.)
                p={n:other[n]|pred[n] for n in data}
                value=score(p,data,True)
                if value>best+1e-6:best=value;winner=(ss,dd,pred)
            s,d,cache[k]=winner;states[k]=(tr,c,s,d)
            log.append({"round":round0,"part":k,"before":before,"after":best,"scale":s.tolist(),"delta":d.tolist()})
    for k,obs in groups.items():
        _,c,s,d=states[k];m=mat_for(s,d,c)
        for ob in obs:ob.matrix_world=m@ob.matrix_world
    bpy.context.view_layer.update()
    A["ribbon_component_regression"]={"before":base,"after":score(combine(cache,data),data,True),"iterations":log,"depth_scale_limit":1.85,"source_only":True,"component_meshes_preserved":True}
    print("P496_RIBBON_LOCAL",base,A["ribbon_component_regression"]["after"],flush=True)

def nape_bun(hair,tracks,views,ray,A):
    # Source-local target is the back region around candidate bun rails
    # plus the gathered lower rear silhouette. No head height cutoff.
    v=views["back"];pts=[]
    for tid,n,g,co,ok in tracks:
        if n=="back" and g=="bun":pts.extend(co[ok].reshape(-1,2))
    pts=np.asarray(pts);assert len(pts)>10
    h,w=v["m"].shape
    x0=max(0,int(np.quantile(pts[:,0],.02))-8);x1=min(w,int(np.quantile(pts[:,0],.98))+8)
    y0=max(0,int(np.quantile(pts[:,1],.05)));y1=min(h,int(np.quantile(pts[:,1],.98))+8)
    data=rays_for(views,ray,4);roi=np.zeros_like(v["m"]);roi[y0:y1,x0:x1]=True
    roi=roi[::4,::4];target=data["back"][3]
    def local(p):return iou(p["back"]&roi,target&roi)
    # Optimize bun independent of joined shell to preserve shell seams.
    # For shell use a smooth regional vertex displacement, applied to
    # every shared seam vertex with the same analytic weight.
    shell=[o for o in hair if "source_shell" in o.name]
    bun=[o for o in hair if o.get("groom_region")=="bun"]
    fixed=[o for o in hair if o not in shell+bun]
    assert shell and bun and fixed
    c=center_of(bun);s=np.ones(3);d=np.zeros(3);tr=build(bun)
    cache={"fixed":mask_cast(build(fixed),data,s,d,np.zeros(3),1.),"shell":mask_cast(build(shell),data,s,d,np.zeros(3),1.),"bun":mask_cast(tr,data,s,d,c,1.)}
    baseline=combine(cache,data);base=local(baseline);globalbase=score(baseline,data)
    def objective(p):return .70*local(p)+.30*score(p,data)
    current=objective(baseline);log=[]
    for step in (.028,.012):
        other=combine({k:p for k,p in cache.items() if k!="bun"},data)
        win=(s,d,cache["bun"]);before=current
        for ax in range(3):
            for sign in (-1,1):
                for mode in ("scale","move"):
                    ss=s.copy();dd=d.copy()
                    if mode=="scale":ss[ax]+=sign*step*4
                    else:dd[ax]+=sign*step
                    if np.max(abs(dd))>.045 or np.min(ss)<.82 or np.max(ss)>1.22:continue
                    p=mask_cast(tr,data,ss,dd,c,1.);comb={n:p[n]|other[n] for n in data};value=objective(comb)
                    if value>current+1e-6 and score(comb,data)>=globalbase-.003:current=value;win=(ss,dd,p)
        s,d,cache["bun"]=win;log.append({"part":"bun","before":before,"after":current,"scale":s.tolist(),"delta":d.tolist()})
    m=mat_for(s,d,c)
    for ob in bun:ob.matrix_world=m@ob.matrix_world
    bpy.context.view_layer.update()
    # Smooth nape-only deformation of the existing source shell.
    # Weight from source rear ROI world z and positive posterior y.
    zmid=v["uc"]-((y0+y1)*.5-v["cy"])*v["sy"]
    zspan=max(.06,(y1-y0)*v["sy"]*.65)
    original=[]
    for ob in shell:
        localp=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get("co",localp);localp=localp.reshape(-1,3)
        world=np.array([tuple(ob.matrix_world@Vector(p)) for p in localp])
        weight=np.exp(-((world[:,2]-zmid)/zspan)**2)*np.clip((world[:,1]-.015)/.20,0,1)
        original.append((ob,localp,world,weight))
    def apply(delta):
        for ob,lp,wp,wgt in original:
            world=wp.copy();world[:,0]*=1+delta[0]*wgt;world[:,1]+=delta[1]*wgt;world[:,2]+=delta[2]*wgt
            im=np.asarray(ob.matrix_world.inverted());q=world@im[:3,:3].T+im[:3,3]
            ob.data.vertices.foreach_set("co",np.asarray(q,np.float32).ravel());ob.data.update()
        bpy.context.view_layer.update()
    other=combine({k:p for k,p in cache.items() if k!="shell"},data)
    delta=np.zeros(3)
    for step in (.025,.012):
        win=(delta,cache["shell"]);before=current
        for ax in range(3):
            for sign in (-1,1):
                dd=delta.copy();dd[ax]+=sign*step*(3 if ax==0 else 1)
                if abs(dd[0])>.15 or np.max(abs(dd[1:]))>.045:continue
                apply(dd);p=mask_cast(build(shell),data,np.ones(3),np.zeros(3),np.zeros(3),1.)
                comb={n:p[n]|other[n] for n in data};value=objective(comb)
                if value>current+1e-6 and score(comb,data)>=globalbase-.003:current=value;win=(dd,p)
        delta,cache["shell"]=win;log.append({"part":"nape_shell","before":before,"after":current,"local_delta":delta.tolist()})
    apply(delta)
    after=combine(cache,data)
    A["nape_bun_regression"]={"before":base,"after":local(after),"global_before":globalbase,"global_after":score(after,data),"source_roi":[x0,y0,x1,y1],"iterations":log,"seam_preserving_weighted_deformation":True,"head_used":False,"proxy_region":True}
    print("P496_NAPE_LOCAL",base,local(after),"global",globalbase,score(after,data),flush=True)
