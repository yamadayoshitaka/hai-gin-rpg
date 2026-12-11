"""P566 targeted source-supported gap closure after P565.
No shell fallback, no relaxing the coverage or eye tests.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
p=ROOT/"p564_hair_bundles.py"
s=p.read_text()
s=change(s,"for o,d,hd,phi,t,name in targets:\n        q,_,_,dist=bt.ray_cast","for target_id,(o,d,hd,phi,t,name) in enumerate(targets):\n        q,_,_,dist=bt.ray_cast")
s=change(s,"if fail:misses.append((phi,t,name))","if fail:misses.append((phi,t,name,target_id))")
s=change(s,"for phi,t,name in misses:","for phi,t,name,target_id in misses:")
s=change(s,"for attempt in range(1,9):","for attempt in range(1,4):")
anchor='coverage={"primary_bundles":primary_count,'
assert s.count(anchor)==1
i=s.index(anchor)
s=s[:i]+'''
# Directly target the actual guide intersection for every remaining ray,
# rather than quantizing the azimuth and repeating a long existing lock.
def local_lock(target_id,attempt):
    global flow_support,total_steps
    o,d,hd,phi,t,name=targets[target_id]
    g,_,_,gd=gt.ray_cast(Vector(o),Vector(d),5*H)
    if g is None or gd>=hd-.00015*H:return False
    g=np.asarray(g,float);n=unit(g-c)
    scalp=hit(ht,n)
    if scalp is None:return False
    # Explicitly preserve the eye opening even for low-confidence rays.
    if g[1]<ec[1]+.025*H and abs(g[0]-ec[0])<.56*eye_width and g[2]<eye_top+.019*H:return False
    if not observed(g,n):return False
    phi=float(math.atan2(n[0],-n[1])%(2*np.pi))
    t=float(math.acos(np.clip(n[2],-1,1)))
    slope,col,support=flow(phi,t,g,n)
    # Short, continuous ribbon following the observed tangent. Anchor at
    # the actual scalp further up the flow, then cross the missing ray.
    span=.16+min(attempt,3)*.035
    step0=.020
    t0=max(.008,t-span)
    t1=min(end(phi)-.003,t+.085+attempt*.012)
    before_ts=np.linspace(t0,t,max(4,int((t-t0)/step0)+2))[:-1]
    after_ts=np.linspace(t,max(t,t1),max(2,int(max(0,t1-t)/step0)+2))[1:]
    ts=np.r_[before_ts,t,after_ts];mid=len(before_ts)
    path=[];normals=[];skins=[];cs=[]
    for k,tt in enumerate(ts):
        ph=phi+np.clip(.18*slope*(tt-t)/max(math.sin(t),.28),-.04,.04)
        q=surface(float(ph),float(tt))
        if k==mid:q=(g,scalp,n)
        if q is None:
            if k<mid:
                path=[];normals=[];skins=[];cs=[]
                continue
            break
        gg,hh,nn=q
        _,cc,sup=flow(float(ph),float(tt),gg,nn)
        path.append(gg);normals.append(nn);skins.append(hh);cs.append(cc)
    if len(path)<4:return False
    path=np.asarray(path);normals=np.asarray(normals);skins=np.asarray(skins)
    if np.min(np.linalg.norm(path-g,axis=1))>1e-6:return False
    ix=int(np.argmin(np.linalg.norm(path-g,axis=1)))
    if ix<2:return False
    cs=gaussian_filter1d(np.asarray(cs),1.,axis=0,mode="nearest")
    j=len(records);base=len(verts);M=len(path)
    pv=[];pc=[]
    for k in range(M):
        nn=normals[k];tangent=unit(path[min(k+1,M-1)]-path[max(0,k-1)])
        side=unit(np.cross(tangent,nn));normal=unit(np.cross(side,tangent))
        if normal@nn<0:normal=-normal
        if np.linalg.norm(side)<.5:return False
        # Broad at the actual gap; tapered ends. Shape is a separate
        # closed flattened lock, not a patch of the provisional shell.
        w=H*(.0045+.0015*min(attempt,4))
        w*=max(.40,min(1.,.42+k*.30,.48+(M-1-k)*.32))
        thick=H*.0022
        blend=min(1.,k/max(1,min(ix,3)))
        center=skins[k]*(1-blend)+path[k]*blend
        for m in range(K):
            a=2*np.pi*m/K
            q=center+side*w*math.cos(a)+normal*thick*math.sin(a)
            if q[1]<ec[1]+.025*H and abs(q[0]-ec[0])<.56*eye_width:
                if q[2]<eye_top+.018*H:return False
            h0,no,_,dist=ht.find_nearest(Vector(q))
            if h0 is not None and (Vector(q)-h0).dot(no)<-.0012*H:
                q=np.asarray(h0)+np.asarray(no)*.0006*H
            pv.append(q.tolist())
            rgb=np.clip(cs[k]*(.95+.05*math.sin(a)),0,1)
            lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            pc.append([*lin.tolist(),1.])
    pf=[]
    for k in range(1,M):
        a=base+(k-1)*K;b=base+k*K
        for m in range(K):pf.append((a+m,a+(m+1)%K,b+(m+1)%K,b+m))
    pf.append(tuple(base+m for m in range(K-1,-1,-1)))
    pf.append(tuple(base+(M-1)*K+m for m in range(K)))
    verts.extend(pv);colors.extend(pc);faces.extend(pf)
    records.append({"bundle":j,"samples":M,"root":skins[0].tolist(),"tip":path[-1].tolist(),"gap_fill":True,"local_ray_target":target_id,"flow_supported_steps":int(support>0)})
    flow_support+=int(support>0);total_steps+=1
    return True
for attempt in range(1,6):
    if not misses:break
    old=len(records);old_misses=len(misses)
    # Group only almost-identical 3D target points; never discard tests.
    visited=set()
    for phi,t,name,target_id in misses:
        o,d,hd,_,_,_=targets[target_id]
        g,_,_,_=gt.ray_cast(Vector(o),Vector(d),5*H)
        if g is None:continue
        key=tuple(np.rint(np.asarray(g)/(.0018*H)).astype(int))
        if key in visited:continue
        visited.add(key)
        local_lock(target_id,attempt)
    if len(records)==old:break
    misses,by=check_coverage()
    history.append({"pass":"local_"+str(attempt),"bundles":len(records),"added":len(records)-old,"exposed":len(misses),"by_view":by})
    print("P566_LOCAL_COVERAGE",attempt,len(records),len(misses),flush=True)
    if len(misses)>=old_misses and attempt>=3:break
''' + s[i:]
ast.parse(s);p.write_text(s)
print("P566_LOCAL_GAP_ADAPTER_READY",flush=True)
