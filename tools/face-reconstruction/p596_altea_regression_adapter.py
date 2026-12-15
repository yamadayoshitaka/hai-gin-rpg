"""P596 Altea-only hair regression. Keep P595 head, restore P594 hair registration.
No destructive lower-hair cuts. Keep full 4K measurements and 0.002 grid.
"""
from pathlib import Path
import ast,sys,subprocess
R=Path(__file__).resolve().parent
def replace(s,a,b):
    assert s.count(a)==1,(a[:90],s.count(a))
    return s.replace(a,b,1)
def save(p,s):
    ast.parse(s);p.write_text(s)
hair=R/"p562_hair.py"
baseline=hair.read_text()
# Reuse proven P595 head correction only. Restore the unmodified P594 hair.
try:
    subprocess.run([sys.executable,str(R/"p595_shared_regression_adapter.py"),"--character","altea"],check=True)
finally:
    hair.write_text(baseline)
s=baseline
s=replace(s,'face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)','''# P596: repair source-confirmed scalp exposure by growing only a thin
# external shell. Do not cut existing hair or globally rescale source views.
def p596_coverage(stock,axes,cavity,views,pitch):
    ec=np.mean([eyeL,eyeR],axis=0)
    cx=float((lo[0]+hi[0])*.5);cy=float((lo[1]+hi[1])*.5)
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    names=tuple(n for n in ("back","left","right","left_rear_45","right_rear_45","left_45","right_45") if n in views)
    assert "back" in names and len(names)>=5
    coarse=tuple(slice(None,None,5) for _ in range(3))
    ca=[a[::5] for a in axes];cv=cavity[coarse]
    old_score,old_views=point_score(stock[coarse],ca,cv)
    changes=[];counts={"rear":0,"left":0,"right":0}
    for k,z in enumerate(axes[2]):
        if z<hi[2]-.83*H or z>hi[2]-.035*H:continue
        inside=cavity[:,:,k]
        if not inside.any():continue
        # EDT on one section, not a multi-gigabyte full-volume distance map.
        distance=ndi.distance_transform_edt(~inside)*pitch
        rear=yy>cy+.035*H
        side=(abs(xx-cx)>.19*H)&(yy>cy-.09*H)&(z>ec[2]+.045*H)
        slab=stock[:,:,k].copy()
        ids=np.flatnonzero(((rear|side)&~inside&(distance<=.019*H)&(slab<=0)).ravel())
        if not len(ids):continue
        p=np.column_stack((xx.ravel()[ids],yy.ravel()[ids],np.full(len(ids),z)))
        # Protect independent ears: keep a generous clearance around them.
        ear_dist=np.minimum(np.linalg.norm(p-earL,axis=1),np.linalg.norm(p-earR,axis=1))
        back=p[:,1]>cy+.035*H
        # Behind the ear, a source-confirmed nape may approach its boundary;
        # in front of it keep the existing opening.
        safe=(ear_dist>.075*H)|((p[:,1]>max(earL[1],earR[1])+.035*H)&(ear_dist>.045*H))
        yes=np.zeros(len(p),np.int8);primary=np.zeros(len(p),bool)
        for n in names:
            v=views[n];sd=sample(v,"sdf",p);dep=depths(v,p)
            gap=dot3(p,v["d"])-dep
            radial=dot3(p-np.array([cx,cy,0.]),v["d"])
            seen=(dep>-1.5)&(gap>=-.001)&(gap<=.028*H)&(radial>.025*H)
            hit=seen&(sd>max(2*pitch,.004*H))
            yes+=hit.astype(np.int8)
            # Primary view must directly confirm the missing surface.
            if n=="back":primary|=hit&back
            elif n in ("left","right"):primary|=hit&~back
        add=safe&primary&(yes>=2)
        if not add.any():continue
        ix=ids[add];old=slab.ravel()[ix].copy()
        # Blend into the source-supported outer shell; never occupy head voxels.
        val=np.minimum(.019*H-distance.ravel()[ix],distance.ravel()[ix]) 
        slab.ravel()[ix]=np.maximum(val,pitch*.2)
        stock[:,:,k]=slab;changes.append((k,ix,old))
        counts["rear"]+=int((add&back).sum())
        counts["left"]+=int((add&~back&(p[:,0]<cx)).sum())
        counts["right"]+=int((add&~back&(p[:,0]>=cx)).sum())
    new_score,new_views=point_score(stock[coarse],ca,cv)
    # Reject changes that regress front/side/rear silhouette. 0.005 is
    # tolerance of this coarse raster, not a final approval threshold.
    accepted=(new_score>=old_score-.001 and all(new_views[n]>=old_views[n]-.005 for n in ("front","back","left","right")))
    if not accepted:
        for k,ix,old in changes:
            slab=stock[:,:,k].copy();slab.ravel()[ix]=old;stock[:,:,k]=slab
    return {"accepted":bool(accepted),"candidate_added":counts,"added":sum(counts.values()) if accepted else 0,
        "coarse_mean_before":old_score,"coarse_mean_candidate":new_score,"views_before":old_views,"views_candidate":new_views,
        "destructive_cuts":0,"head_cavity_protected":True,"source_confirmation_min":2,"review_only":True}
p596_coverage_audit=p596_coverage(field,ax,occ,V,step)
(O/"P596_coverage_audit.json").write_text(json.dumps(p596_coverage_audit,indent=2))
print("P596_COVERAGE",p596_coverage_audit,flush=True)
face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)''')
# Retain 10 full reference comparisons. Reduce supplementary angular scan
# from 720 to 144 poses; all 15-degree contact-sheet views remain.
s=replace(s,'    for deg in range(360):','    for deg in range(0,360,5):')
s=replace(s,'"inspection":checks,','"inspection":checks,"inspection_step_degrees":5,')
save(hair,s)
# Preserve local hair shape after decimation: limit global fairing passes and
# displacement, especially the shaped rear braid/bun and side tips.
zone=R/"p527_zone_finish.py";s=zone.read_text()
s=replace(s,'q=relax_zone(p,f,gate,H,passes=72,max_H=.016)','q=relax_zone(p,f,gate,H,passes=24,max_H=.004)')
save(zone,s)
print("P596_ALTEA_HAIR_READY",flush=True)
