"""P570: verify each remaining short fringe lock against exact scalp
and visible-eye rays before accepting it. Preserve P569 texture planting.
No removal of coverage samples and no solid fallback.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)
s=(ROOT/"p564_hair_bundles.py").read_text()
s=change(s,'coverage={"exact_repair_history":exact_history', '''
# Final small-scale source-texture lock correction. A candidate is
# accepted only if its own BVH intersects the actual missed ray in
# front of the skin AND it does not hide a currently visible eye ray.
# Previous code shifted the whole central ring with a broad eye box,
# then accepted a strand even when the intended ray remained missed.
eye_points,eye_faces=mesh(eyes)
eye_tree=BVHTree.FromPolygons([Vector(p) for p in eye_points],eye_faces,all_triangles=False)
elo,ehi=eye_points.min(0),eye_points.max(0)
eye_rays=[]
for zz in np.linspace(elo[2],ehi[2],64):
    for xx in np.linspace(elo[0],ehi[0],192):
        oo=Vector((float(xx),float(elo[1]-2),float(zz)));dd=Vector((0,1,0))
        ee,_,_,ed=eye_tree.ray_cast(oo,dd,4)
        hh,_,_,hd0=ht.ray_cast(oo,dd,4)
        if ee is not None and (hh is None or hd0>=ed-.0008):
            eye_rays.append((oo,dd,float(ed)))
assert len(eye_rays)>20
def verified_short_lock(i):
    global flow_support,total_steps
    o,d,hd,phi,t,name=targets[i]
    o=np.asarray(o,float);d=unit(np.asarray(d,float))
    g,gn,_,gd=gt.ray_cast(Vector(o),Vector(d),5*H)
    h,hn,_,hd0=ht.ray_cast(Vector(o),Vector(d),5*H)
    if g is None or h is None or gd>=hd0-.0005*H:return False,"insufficient source depth"
    g=np.asarray(g,float);h=np.asarray(h,float)
    n=unit(g-c)
    tx=sample_texture(phi,t)
    if tx is None:slope,col,support=flow(phi,t,g,n);ang=math.atan(slope)
    else:ang,col,support=tx
    aa=np.array([math.sin(phi)*math.cos(t),-math.cos(phi)*math.cos(t),-math.sin(t)])
    bb=np.array([math.cos(phi),math.sin(phi),0.])
    tangent=unit(aa*math.cos(ang)+bb*math.sin(ang))
    # In the exact source camera plane, the middle cross-section passes
    # through the missed ray. A real closed, tapered lock follows the
    # projected texture tangent and is connected to measured scalp.
    tangent=unit(tangent-d*np.dot(tangent,d))
    if np.linalg.norm(tangent)<.8:tangent=unit(np.cross(d,np.array([1.,0.,0.])))
    side=unit(np.cross(tangent,d))
    if np.linalg.norm(side)<.8:return False,"degenerate direction"
    for length,width in ((.016,.0045),(.010,.003),(.006,.0018),(.022,.0065)):
        length*=H;width*=H
        rv=[];rf=[];cc=[]
        for j,a in enumerate(np.linspace(-1,1,13)):
            taper=max(.32,1.-.60*abs(a)**3)
            for m in range(K):
                theta0=2*np.pi*m/K
                oo=o+tangent*(length*a)+side*(width*taper*math.cos(theta0))
                gg,_,_,gdist=gt.ray_cast(Vector(oo),Vector(d),5*H)
                hh,_,_,hdist=ht.ray_cast(Vector(oo),Vector(d),5*H)
                if gg is None or hh is None or gdist>=hdist-.0002*H:
                    # Near source boundary taper to the exact measured
                    # center rather than extend into a new skin region.
                    oo=o+tangent*(length*a*.35)+side*(width*taper*math.cos(theta0)*.35)
                    gg,_,_,gdist=gt.ray_cast(Vector(oo),Vector(d),5*H)
                    hh,_,_,hdist=ht.ray_cast(Vector(oo),Vector(d),5*H)
                if gg is None or hh is None or gdist>=hdist-.0002*H:
                    oo=o.copy();gdist=gd;hdist=hd0
                depth=hdist-gdist
                rootblend=min(1.,j/2.)
                z=hdist-.0005*H
                center=gdist+min(.0010*H,depth*.18)
                z=z*(1-rootblend)+center*rootblend
                thick=min(.0016*H,max(.00035*H,depth*.20))
                p=oo+d*(z-thick*math.sin(theta0))
                rv.append(p.tolist())
                rgb=np.clip(col*(.96+.04*math.sin(theta0)),0,1)
                lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
                cc.append([*lin.tolist(),1.])
            if j:
                a0=(j-1)*K;b0=j*K
                for m in range(K):rf.append((a0+m,a0+(m+1)%K,b0+(m+1)%K,b0+m))
        rf.append(tuple(range(K-1,-1,-1)))
        rf.append(tuple(12*K+m for m in range(K)))
        candidate=BVHTree.FromPolygons([Vector(p) for p in rv],rf,all_triangles=False)
        q,_,_,dist=candidate.ray_cast(Vector(o),Vector(d),5*H)
        if q is None or dist>=hd0-.0004*H:continue
        # Only reject actual visible eye obstruction, not a broad
        # rectangle containing the eye, forehead and temple.
        blocked=False
        for oo,dd,ed in eye_rays:
            q,_,_,dist=candidate.ray_cast(oo,dd,4)
            if q is not None and dist<ed-.0008:blocked=True;break
        if blocked:continue
        base=len(verts);verts.extend(rv);colors.extend(cc)
        faces.extend(tuple(base+j for j in f) for f in rf)
        records.append({"bundle":len(records),"samples":13,"root":h.tolist(),"tip":rv[-1],"flow_supported_steps":int(support>.025)*13,"exact_gap_lock":True,"verified_short_lock":True,"ray_id":int(i)})
        flow_support+=int(support>.025)*13;total_steps+=13
        return True,"verified"
    return False,"no source-supported eye-safe candidate"
verified_history=[]
# Include actual missed rays and nearby frontal rays to preserve a
# small reserve against float rounding and movement in final Assy.
# Do not change the original coverage target set.
pending0=remaining_rays()
near_ids=[]
if pending0:
    for i,(o,d,hd,ph,tt,name) in enumerate(targets):
        if name!="front":continue
        if any(targets[j][5]=="front" and np.linalg.norm(np.asarray(o)-np.asarray(targets[j][0]))<.012*H for j in pending0):
            near_ids.append(i)
for attempt in range(3):
    pending=remaining_rays()
    todo=list(dict.fromkeys(pending+(near_ids if attempt==0 else [])))
    if not todo:break
    details=[]
    for i in todo:
        ok,reason=verified_short_lock(i)
        details.append({"ray_id":int(i),"view":targets[i][5],"accepted":ok,"reason":reason})
    misses,by=check_coverage()
    verified_history.append({"attempt":attempt+1,"details":details,"remaining":len(misses)})
    if not misses or not any(v["accepted"] for v in details):break
(O/"P570_verified_locks.json").write_text(json.dumps({"history":verified_history,"remaining_ray_ids":remaining_rays(),"original_target_count":len(targets),"eye_safety_rays":len(eye_rays)},indent=2))
coverage={"verified_repair_history":verified_history,"exact_repair_history":exact_history''')
s=change(s,'result={"revision":"P569"','result={"revision":"P570"')
save("p564_hair_bundles.py",s)
# Retain exact failing ray IDs after final motion. The pass criterion
# remains zero, so numerical/registration issues can be diagnosed
# without relaxing or silently discarding any ray.
s=(ROOT/"p528_hair_assy.py").read_text()
s=change(s,'by={};count=0','by={};count=0;failed_ids=[]')
s=change(s,'row["samples"]+=1;row["exposed"]+=int(fail);count+=1','row["samples"]+=1;row["exposed"]+=int(fail);count+=1\n        if fail:failed_ids.append(int(i))')
s=change(s,'return {"samples":count,"exposed":exposed,"by_view":by,','return {"samples":count,"exposed":exposed,"failed_ray_ids":failed_ids,"by_view":by,')
save("p528_hair_assy.py",s)
print("P570_VERIFIED_FRINGE_ADAPTER_READY",flush=True)
