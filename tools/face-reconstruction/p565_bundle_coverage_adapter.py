"""P565: fill exposed scalp with additional real, disconnected hair locks.
Keep the P564 source-flow guide disposable. Measure actual BVH coverage
before each additional pass; never use a solid cap as a fallback.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)
s=(ROOT/"p564_hair_bundles.py").read_text()
start=s.index("for j,phi0 in enumerate(phis):")
end0=s.index("# 4. Remove every provisional object.",start)
block=s[start:end0]
block=block[:block.index("assert len(records)>=N*.70")]
block=block.replace("for j,phi0 in enumerate(phis):\n    phi=float(phi0);t=.024+.018*(j%3);","def add_bundle(phi0,fill=False,start_t=None):\n    global flow_support,total_steps\n    j=len(records)\n    phi=float(phi0);t=(.024+.018*(j%3)) if start_t is None else float(start_t);")
block=block.replace("stop=end(phi)-(.006 if j%2 else .024)","stop=end(phi)-(.002 if fill else (.006 if j%2 else .024))")
block=block.replace("if len(path)<9:continue","if len(path)<9:return False")
block=block.replace("phi0+np.clip(phi-phi0,-.075,.075)","phi0+np.clip(phi-phi0,-(.026 if fill else .075),(.026 if fill else .075))")
block=block.replace("halfwidth*=taper","halfwidth*=max(.58,taper) if fill else taper\n        if fill:halfwidth*=1.40")
block=block.replace("center=skin[k]*(1-rootblend)+(path[k]-normal*thick*.72)*rootblend","center=skin[k]*(1-rootblend)+(path[k]-normal*thick*(1.25 if fill else .72))*rootblend")
block=block.replace('"flow_supported_steps":sum(x>0 for x in supports)})','"flow_supported_steps":sum(x>0 for x in supports),"gap_fill":fill})\n    return True')
s=s[:start]+block+'''
for phi0 in phis:
    add_bundle(float(phi0))
assert len(records)>=N*.70,"too few independent rooted primary bundles"
primary_count=len(records)

# The target is the visible scalp actually covered by the provisional
# source-derived guide. Exclude a narrow strip at the measured hairline;
# natural parting and exposed ears/forehead are not treated as bald spots.
# Test radial samples plus orthographic source-camera projections.
targets=[]
for phi in np.linspace(0,2*np.pi,384,endpoint=False):
    for t in np.linspace(.045,max(.046,end(phi)-.045),76):
        q=surface(float(phi),float(t))
        if q is None:continue
        g,h,n=q
        if not observed(g,n):continue
        targets.append((c+D*n,-n,float(np.linalg.norm(c+D*n-h)),float(phi),float(t),"radial"))
# Project from the exact registered source cameras. Only source hair
# interior rays on which the guide actually covers the head are targets.
for k,v in enumerate(views):
    d,r,u,fac,scale,rc,uc,cx,cy,rgb,alpha,coh,ang=v
    hh,ww=alpha.shape
    inner=cv2.erode(alpha.astype(np.uint8),np.ones((7,7),np.uint8))>0
    yy,xx=np.where(inner)
    if not len(xx):continue
    for iy in np.linspace(yy.min(),yy.max(),112).astype(int):
        for ix in np.linspace(xx.min(),xx.max(),112).astype(int):
            if not inner[iy,ix]:continue
            o=r*((ix/fac-cx)*scale+rc)+u*(uc-(iy/fac-cy)*scale)+d*2.5*H
            gh,_,_,gd=gt.ray_cast(Vector(o),Vector(-d),5*H)
            hh0,_,_,hd=ht.ray_cast(Vector(o),Vector(-d),5*H)
            if gh is None or hh0 is None or gd>=hd-.001*H:continue
            n=unit(np.asarray(gh)-c)
            phi=float(math.atan2(n[0],-n[1])%(2*np.pi));t=float(math.acos(np.clip(n[2],-1,1)))
            if t>end(phi)-.035 or t<.025:continue
            targets.append((o,-d,float(hd),phi,t,order[k]))
assert len(targets)>10000,"insufficient scalp coverage samples"
def check_coverage():
    bt=BVHTree.FromPolygons([Vector(p) for p in verts],faces,all_triangles=False)
    misses=[];by={}
    for o,d,hd,phi,t,name in targets:
        q,_,_,dist=bt.ray_cast(Vector(o),Vector(d),5*H)
        fail=q is None or dist>=hd-.00015*H
        row=by.setdefault(name,{"samples":0,"exposed":0})
        row["samples"]+=1;row["exposed"]+=int(fail)
        if fail:misses.append((phi,t,name))
    return misses,by
history=[]
misses,by=check_coverage()
history.append({"pass":0,"bundles":len(records),"exposed":len(misses),"by_view":by})
# Cluster gaps in angular bins, add independently traced overlapping
# locks at the center of each uncovered group, and recast every ray.
# A bounded run is honest: unresolved samples are reported as failure.
MAX_BUNDLES=768
for attempt in range(1,9):
    if not misses or len(records)>=MAX_BUNDLES:break
    bins={}
    for phi,t,name in misses:
        key=int((phi%(2*np.pi))*384/(2*np.pi))%384
        bins.setdefault(key,[]).append((phi,t))
    old=len(records)
    for key,pts in sorted(bins.items(),key=lambda x:-len(x[1])):
        if len(records)>=MAX_BUNDLES:break
        ph=float(np.angle(np.mean(np.exp(1j*np.asarray([p[0] for p in pts]))))%(2*np.pi))
        # Stagger roots across passes so lower gaps are filled with
        # real short locks as well as crown-to-nape ones.
        earliest=min(p[1] for p in pts)
        start=max(.018,earliest-(.34 if attempt%2 else .52))
        if earliest<.14:start=.008
        add_bundle(ph,fill=True,start_t=start)
    if len(records)==old:break
    misses,by=check_coverage()
    history.append({"pass":attempt,"bundles":len(records),"added":len(records)-old,"exposed":len(misses),"by_view":by})
    print("P565_COVERAGE",attempt,len(records),len(misses),flush=True)
coverage={"primary_bundles":primary_count,"additional_bundles":len(records)-primary_count,"target_samples":len(targets),"remaining_exposed_samples":len(misses),"pass":not misses,"history":history,"target_scope":"source-supported guide interior covering scalp, radial and ten source camera views; hairline margin excluded","visual_approval":False}
(O/"P565_scalp_coverage.json").write_text(json.dumps(coverage,indent=2))
np.savez_compressed(O/"P565_coverage_rays.npz",origins=np.asarray([x[0] for x in targets],np.float32),directions=np.asarray([x[1] for x in targets],np.float32),depths=np.asarray([x[2] for x in targets],np.float32),views=np.asarray([x[5] for x in targets]))
''' +s[end0:]
s=change(s,'result={"revision":"P564"','result={"revision":"P565","coverage":coverage')
save("p564_hair_bundles.py",s)

# Periodic UV edge blending: match left/right atlas endpoints smoothly
# without blurring the rest of the head. The source-backed atlas stays 4K.
s=(ROOT/"p562_head.py").read_text()
s=change(s,'Image.fromarray(atlas).save(O/"P516_skin_atlas.png")',
'''seam_before=float(np.mean(np.linalg.norm(atlas[:,0].astype(float)-atlas[:,-1].astype(float),axis=1)))
edge=(atlas[:,0].astype(float)+atlas[:,-1].astype(float))*.5
for k in range(24):
    w=.5+.5*np.cos(np.pi*k/24)
    atlas[:,k]=np.uint8(np.clip(atlas[:,k]*(1-w)+edge*w,0,255))
    atlas[:,-1-k]=np.uint8(np.clip(atlas[:,-1-k]*(1-w)+edge*w,0,255))
seam_after=float(np.mean(np.linalg.norm(atlas[:,0].astype(float)-atlas[:,-1].astype(float),axis=1)))
(O/"P565_uv_seam.json").write_text(json.dumps({"before_rgb_delta":seam_before,"after_rgb_delta":seam_after,"periodic_atlas":True,"visual_approval":False},indent=2))
Image.fromarray(atlas).save(O/"P516_skin_atlas.png")''')
save("p562_head.py",s)
# Recheck on final skinned geometry, including sway, after the existing
# collision and eye tests. The original guide is not reimported.
s=(ROOT/"p528_hair_assy.py").read_text()
s=change(s,'checks={};eye_checks={}', '''with np.load("work/p527/P565_coverage_rays.npz") as z:coverage_rays={k:z[k] for k in z.files}
def final_scalp_coverage(frame):
    dg=bpy.context.evaluated_depsgraph_get()
    def bvh(obs):
        pp=[];ff=[];off=0
        for o in obs:
            e=o.evaluated_get(dg);me=e.to_mesh()
            try:
                pp.extend(e.matrix_world@v.co for v in me.vertices)
                ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons);off+=len(me.vertices)
            finally:e.to_mesh_clear()
        return BVHTree.FromPolygons(pp,ff,all_triangles=False)
    ht=bvh(head);bt=bvh(hair)
    by={};count=0
    # Full target grid on neutral frame; deterministic quarter grid for
    # sway frames, explicitly report each sample count.
    stride=1 if frame==1 else 4
    for i in range(0,len(coverage_rays["depths"]),stride):
        o=Vector(coverage_rays["origins"][i]);d=Vector(coverage_rays["directions"][i])
        h,_,_,hd=ht.ray_cast(o,d,5.)
        if h is None:continue
        q,_,_,qd=bt.ray_cast(o,d,5.)
        fail=q is None or qd>=hd-.00015
        name=str(coverage_rays["views"][i]);row=by.setdefault(name,{"samples":0,"exposed":0})
        row["samples"]+=1;row["exposed"]+=int(fail);count+=1
    exposed=sum(x["exposed"] for x in by.values())
    return {"samples":count,"exposed":exposed,"by_view":by,"pass":bool(count>1000 and exposed==0)}
checks={};eye_checks={};scalp_checks={}''')
s=change(s,'eye_checks[str(frame)]=eye_visibility()','eye_checks[str(frame)]=eye_visibility();scalp_checks[str(frame)]=final_scalp_coverage(frame)')
s=change(s,'(O/"P563_eye_visibility_audit.json").write_text', '''(O/"P565_final_scalp_coverage.json").write_text(json.dumps({"frames":scalp_checks,"pass":all(v["pass"] for v in scalp_checks.values()),"visual_approval":False},indent=2))
(O/"P563_eye_visibility_audit.json").write_text''')
save("p528_hair_assy.py",s)
print("P565_COVERAGE_ADAPTER_READY",flush=True)
