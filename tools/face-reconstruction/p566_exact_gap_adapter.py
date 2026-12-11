"""P566: exact-ray gap repair after P565 angular bundle refinement.
Keep source guide temporary, do not relax coverage or eye visibility tests.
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
s=change(s,"for attempt in range(1,9):","for attempt in range(1,4):")
s=change(s,'coverage={"primary_bundles":primary_count', '''
# P565 plateaued after 3 passes because grouping by azimuth alone loses
# the exact missed ray and the original hair surface intersection.
# Keep every target ray unchanged. Add locally traced, flattened short
# locks through the precise guide hit rather than repeating long locks.
local_face_start=len(faces)
def remaining_rays():
    bt=BVHTree.FromPolygons([Vector(p) for p in verts],faces,all_triangles=False)
    out=[]
    for i,(o,d,hd,phi,t,name) in enumerate(targets):
        q,_,_,dist=bt.ray_cast(Vector(o),Vector(d),5*H)
        if q is None or dist>=hd-.00015*H:out.append(i)
    return out
def local_lock(i,attempt):
    global flow_support,total_steps
    o,d,hd,phi,t,name=targets[i]
    g,gn,_,gd=gt.ray_cast(Vector(o),Vector(d),5*H)
    if g is None or gd>=hd-.001*H:return False
    g=np.asarray(g,float);n=unit(g-c)
    # The exact target is on the guide, not a guessed radial center.
    # Follow the measured source flow on the tangent plane.
    slope,col,support=flow(phi,t,g,n)
    tangent=unit(np.array([math.sin(phi)*math.cos(t),-math.cos(phi)*math.cos(t),-math.sin(t)])+slope*np.array([math.cos(phi),math.sin(phi),0.]))
    tangent=unit(tangent-n*np.dot(tangent,n))
    side=unit(np.cross(tangent,n))
    if np.linalg.norm(side)<.9:return False
    length=(.045+.008*attempt)*H
    width=(.009+.003*attempt)*H
    # Short closed ribbon centered on actual gap; root touches scalp.
    # At least one central ring lies exactly on the source guide hit.
    # Conform other rings to the original envelope by radial rays.
    rings=[];ringcols=[]
    for a in np.linspace(-1.,1.,13):
        q=g+tangent*length*a
        nn=unit(q-c)
        hh=hit(ht,nn);gg=hit(gt,nn)
        if hh is None or gg is None:
            if abs(a)<.001: return False
            # Do not extrapolate beyond the guide. Collapse unsupported
            # tip to a nearby supported ring instead of inventing length.
            continue
        if abs(a)<.001:gg=g.copy();nn=n.copy()
        if np.dot(gg-hh,nn)<-.001*H:continue
        if gg[1]<ec[1]+.025*H and abs(gg[0]-ec[0])<.56*eye_width and gg[2]<eye_top+.018*H:continue
        ss=unit(side-nn*np.dot(side,nn))
        if np.linalg.norm(ss)<.9:continue
        # A little overlap at the tips; no cylindrical tube or scalp cap.
        taper=max(.30,1.-.65*abs(a)**3)
        thick=max(.00065*H,min(.0025*H,width*.22))
        center=gg-nn*thick*.30
        if a<-.82:center=hh+nn*.0008*H
        ring=[]
        for m in range(K):
            ang=2*np.pi*m/K
            p=center+ss*(width*taper*math.cos(ang))+nn*(thick*math.sin(ang))
            # Prevent a repair lock from covering an eye. Refuse this
            # candidate if the exact gap is incompatible with eye guard.
            if p[1]<ec[1]+.025*H and abs(p[0]-ec[0])<.56*eye_width and p[2]<eye_top+.018*H:return False
            h0,no,_,dist=ht.find_nearest(Vector(p))
            if h0 is not None and float((Vector(p)-h0).dot(no))<-.0012*H:
                p=np.asarray(h0)+np.asarray(no)*.0008*H
            ring.append(p.tolist())
        rings.append((float(a),ring,hh))
        _,rgb,_=flow(phi,t,gg,nn)
        ringcols.append(rgb)
    if len(rings)<5 or not any(abs(a)<.001 for a,_,_ in rings) or rings[0][0]>-.82:return False
    base=len(verts)
    for k,(_,ring,_) in enumerate(rings):
        for m,p in enumerate(ring):
            verts.append(p)
            rgb=np.clip(ringcols[k]*(.96+.045*math.sin(2*np.pi*m/K)),0,1)
            lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            colors.append([*lin.tolist(),1.])
        if k:
            a=base+(k-1)*K;b=base+k*K
            for m in range(K):faces.append((a+m,a+(m+1)%K,b+(m+1)%K,b+m))
    faces.append(tuple(base+m for m in range(K-1,-1,-1)))
    faces.append(tuple(base+(len(rings)-1)*K+m for m in range(K)))
    records.append({"bundle":len(records),"samples":len(rings),"root":rings[0][2].tolist(),"tip":rings[-1][1][0],"flow_supported_steps":int(support>0)*len(rings),"exact_gap_lock":True})
    flow_support+=int(support>0)*len(rings);total_steps+=len(rings)
    return True
exact_history=[]
for attempt in range(1,5):
    pending=remaining_rays()
    if not pending:break
    old=len(records)
    # Deduplicate in 3D around guide hit rather than by camera or azimuth.
    centers=[]
    for i in pending:
        o,d,hd,phi,t,name=targets[i]
        q,_,_,_=gt.ray_cast(Vector(o),Vector(d),5*H)
        if q is None:continue
        p=np.asarray(q,float)
        if any(np.linalg.norm(p-v)<.004*H for v in centers):continue
        if local_lock(i,attempt):centers.append(p)
        if len(records)-old>=180:break
    misses,by=check_coverage()
    exact_history.append({"pass":attempt,"added":len(records)-old,"remaining":len(misses),"by_view":by})
    print("P566_EXACT_GAPS",attempt,len(records),len(misses),flush=True)
    if len(records)==old or not misses:break
coverage={"exact_repair_history":exact_history,"exact_gap_locks":sum(bool(x.get("exact_gap_lock")) for x in records),"primary_bundles":primary_count''')
s=change(s,'me.materials.append(mat)\nme.update()','''me.materials.append(mat)
# Static, rooted repair locks use a separate material label with identical
# visual appearance. Original long locks retain their sway weights.
repair_mat=mat.copy();repair_mat.name="P566_rooted_gap_lock";me.materials.append(repair_mat)
for poly in me.polygons:
    if poly.index>=local_face_start:poly.material_index=1
me.update()''')
s=change(s,'result={"revision":"P565"','result={"revision":"P566"')
save("p564_hair_bundles.py",s)
s=(ROOT/"p527_motion.py").read_text()
s=change(s,'scores*=mobile[:,None]','''scores*=mobile[:,None]
fixed_gap_ids=[i for i,m in enumerate(materials) if m and "P566_rooted_gap_lock" in m.name]
if fixed_gap_ids:
    ids=np.unique(f[np.isin(mi,fixed_gap_ids)])
    scores[ids]=0.
''')
save("p527_motion.py",s)
print("P566_EXACT_GAP_ADAPTER_READY",flush=True)
