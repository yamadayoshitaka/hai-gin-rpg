"""P569: physical texture-root spacing, bidirectional flow and gap-centered
ribbons. Retain P568 texture field, original coverage target rays and gates.
No solid scalp cap, no fallback to old hair geometry.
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
a=s.index("def add_bundle(phi0,fill=False,start_t=None):")
b=s.index("primary_count=len(records)",a)
s=s[:a]+'''
# Plant at measured surface coordinates. A physical spacing, not a fixed
# longitude count, determines both root density and width. Trace both
# directions of the axial texture field around each seed.
from scipy.spatial import cKDTree
SPACING=.022*H
root_positions=[]
seed_keys=set()
def trace_half(phi,t,sign,max_steps):
    out=[]
    old=None
    for k in range(max_steps):
        q=surface(phi,t);data=sample_texture(phi,t)
        if q is None or data is None or t>end(phi)+.005:break
        p,h,n=q;ang,col,confidence=data
        if old is not None and np.linalg.norm(p-old)<.00015*H:break
        out.append((p,h,n,col,confidence,phi,t))
        old=p
        # The projected field is axial; choose the signed tangent and
        # integrate in physical units using local surface derivatives.
        step=.008*H
        rr=max(.12*H,float(np.linalg.norm(p-c)))
        along=math.cos(ang);across=math.sin(ang)
        if confidence<.025:along,across=1.,0.
        dt=sign*step*along/rr
        dp=sign*step*across/max(.05*H,rr*abs(math.sin(t)))
        # Keep integration stable at the crown singularity.
        t+=float(np.clip(dt,-.04,.04))
        phi+=float(np.clip(dp,-.10,.10))
    return out

def add_bundle(phi0,fill=False,start_t=None):
    global flow_support,total_steps
    t0=.08 if start_t is None else float(start_t)
    q0=surface(float(phi0),t0)
    if q0 is None or sample_texture(float(phi0),t0) is None:return False
    key=texcoord(float(phi0),t0)
    if key in seed_keys and not fill:return False
    # Span the seed itself: the former downstream-only tracing left
    # every planted row's root-side strip exposed.
    neg=trace_half(float(phi0),t0,-1,16 if not fill else 24)
    pos=trace_half(float(phi0),t0,1,24 if not fill else 32)
    rows=neg[:0:-1]+pos if neg and pos else (pos or neg[::-1])
    if len(rows)<4:return False
    path=np.asarray([r[0] for r in rows]);skin=np.asarray([r[1] for r in rows])
    normals=np.asarray([r[2] for r in rows]);cols=gaussian_filter1d(np.asarray([r[3] for r in rows]),1.2,axis=0,mode="nearest")
    M=len(rows);j=len(records);base=len(verts)
    # Cross-flow surface coverage: overlap the root-spacing footprint.
    # Actual width narrows near source edges rather than across the whole
    # strand. Flattened cross sections preserve an identifiable bundle.
    widths=[];rings=[]
    for k in range(M):
        n=normals[k]
        tangent=unit(path[min(M-1,k+1)]-path[max(0,k-1)])
        side=unit(np.cross(tangent,n));normal=unit(np.cross(side,tangent))
        if np.linalg.norm(side)<.8:return False
        if normal@n<0:normal=-normal
        frac=k/max(1,M-1)
        taper=min(1.,.72+frac*5.,.55+(1-frac)*6.)
        halfwidth=SPACING*(.93 if fill else .82)*taper
        # Check both lateral sides against the source texture domain.
        # Conform each cross section to the real guide's curvature.
        ring=[]
        for m in range(K):
            ang=2*np.pi*m/K
            dest=path[k]+side*(halfwidth*math.cos(ang))
            nn=unit(dest-c)
            ph=float(math.atan2(nn[0],-nn[1])%(2*np.pi))
            tt=float(math.acos(np.clip(nn[2],-1,1)))
            lat=surface(ph,tt)
            if lat is None or sample_texture(ph,tt) is None:
                # Shrink unsupported edge locally, retaining the actual
                # observed center. Never fill unobserved scalp globally.
                for scale in (.65,.35,.0):
                    dest=path[k]+side*(halfwidth*math.cos(ang)*scale)
                    nn=unit(dest-c)
                    ph=float(math.atan2(nn[0],-nn[1])%(2*np.pi))
                    tt=float(math.acos(np.clip(nn[2],-1,1)))
                    lat=surface(ph,tt)
                    if lat is not None and sample_texture(ph,tt) is not None:break
            gg,hh,nn=lat if lat is not None else (path[k],skin[k],n)
            thick=min(.004*H,max(.0010*H,halfwidth*.24))
            # Plant the first ring on the actual scalp. Remaining rings
            # are supported by the measured depth, with a small overlap.
            rootblend=min(1.,k/1.5)
            center=(hh+nn*.001*H)*(1-rootblend)+(gg-nn*thick*.2)*rootblend
            p=center+nn*(thick*math.sin(ang))
            if p[1]<ec[1]+.025*H and abs(p[0]-ec[0])<.56*eye_width:
                p[2]=max(p[2],eye_top+.018*H)
            h0,no,_,dist=ht.find_nearest(Vector(p))
            if h0 is not None and float((Vector(p)-h0).dot(no))<-.0012*H:p=np.asarray(h0)+np.asarray(no)*.0006*H
            ring.append(p.tolist())
        rings.append(ring);widths.append(halfwidth)
    for k,ring in enumerate(rings):
        verts.extend(ring)
        for m in range(K):
            rgb=np.clip(cols[k]*(.96+.045*math.sin(2*np.pi*m/K)+.018*math.cos(j*1.618)),0,1)
            lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            colors.append([*lin.tolist(),1.])
        if k:
            a=base+(k-1)*K;b=base+k*K
            for m in range(K):faces.append((a+m,a+(m+1)%K,b+(m+1)%K,b+m))
    faces.append(tuple(base+m for m in range(K-1,-1,-1)))
    faces.append(tuple(base+(M-1)*K+m for m in range(K)))
    supported=sum(r[4]>.025 for r in rows)
    flow_support+=supported;total_steps+=M
    records.append({"bundle":j,"samples":M,"root":skin[0].tolist(),"tip":path[-1].tolist(),"flow_supported_steps":supported,"gap_fill":fill,"texture_root_uv":[float(phi0%(2*np.pi)/(2*np.pi)),float(t0/TMAX)],"mean_halfwidth":float(np.mean(widths))})
    root_positions.append(q0[1]);seed_keys.add(key)
    return True

# Farthest-point sampling on actual scalp surface, restricted to the
# texture mask. This yields near-uniform physical separation even where
# longitude converges, instead of placing hundreds of redundant roots.
candidates=[];uv=[]
for iy in range(0,UH,3):
    t=.012+(TMAX-.012)*iy/(UH-1)
    for ix in range(0,UW,4):
        if not validtex[iy,ix]:continue
        phi=ix*2*np.pi/UW;q=surface(phi,t)
        if q is None:continue
        candidates.append(q[1]);uv.append((phi,t))
points=np.asarray(candidates,np.float32)
assert len(points)>1000
# Deterministic farthest insertion, limit count for mobile review.
min_d=np.full(len(points),np.inf,np.float32);chosen=0;attempted=0
i=int(np.argmax(points[:,2]))
for _ in range(1450):
    if min_d[i]<SPACING**2:break
    phi,t=uv[i];attempted+=1
    if add_bundle(phi,start_t=t):chosen+=1
    delta=points-points[i];min_d=np.minimum(min_d,np.einsum("ij,ij->i",delta,delta))
    i=int(np.argmax(min_d))
assert len(records)>=128,"insufficient texture-rooted hair locks"
texture_report={"revision":"P569","planting_domain":"registered source alpha on scalp UV","texture_field_size":[UW,UH],"preview_texture_size":[4096,2048],"valid_texels":int(validtex.sum()),"flow_confident_texels":int(np.count_nonzero(validtex&(conftex>.025))),"physical_root_spacing_H":SPACING/H,"bidirectional_flow":True,"seed_candidates":attempted,"initial_texture_rooted_bundles":len(records),"guide_role":"temporary depth constraint only","visual_approval":False}
(O/"P568_texture_planting.json").write_text(json.dumps(texture_report,indent=2))
''' +s[b:]
# Keep measured coverage targets, but repair gap distribution in 3D rather
# than starving later source directions at the 180-lock per-pass limit.
s=change(s,'MAX_BUNDLES=max(900,primary_count+360)','MAX_BUNDLES=primary_count+360')
s=change(s,'    for i in pending:\n        o,d,hd,phi,t,name=targets[i]','''    # Round-robin source directions; spatial deduplication is performed
    # below on exact guide-hit coordinates, not camera ordering.
    groups={}
    for i in pending:groups.setdefault(targets[i][5],[]).append(i)
    fair=[]
    for j in range(max(len(v) for v in groups.values())):
        for group in groups.values():
            if j<len(group):fair.append(group[j])
    for i in fair:
        o,d,hd,phi,t,name=targets[i]''')
s=change(s,'    slope,col,support=flow(phi,t,g,n)','''    slope,col,support=flow(phi,t,g,n)
    tx=sample_texture(phi,t)
    if tx is not None:
        ang,col,support=tx
        slope=float(np.clip(math.tan(ang),-3.,3.))''')
s=change(s,'result={"revision":"P568"','result={"revision":"P569"')
s=change(s,'"hair_method":"P568 texture-space planted independent bundles"','"hair_method":"P569 physical-spaced texture-flow ribbons"')
save("p564_hair_bundles.py",s)
print("P569_TEXTURE_DENSITY_ADAPTER_READY",flush=True)
