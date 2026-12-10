"""P526 coordinate-based finish and seam QC. No character-specific size.
All tolerances expressed relative to normalized head height."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
def xyz(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
def triangles(o):
    o.data.calc_loop_triangles()
    return np.array([tuple(t.vertices) for t in o.data.loop_triangles],np.int32)
def adj(f,n):
    a=f.ravel();b=np.roll(f,-1,axis=1).ravel()
    degree=np.maximum(np.bincount(a,minlength=n)+np.bincount(b,minlength=n),1)
    return a,b,degree
def average(q,a,b,degree):
    n=len(q)
    return np.column_stack([(np.bincount(a,weights=q[b,c],minlength=n)+np.bincount(b,weights=q[a,c],minlength=n))/degree for c in range(q.shape[1])]).astype(np.float32)
def normals(p,f):
    v=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    a=np.repeat(v,3,axis=0);ids=f.ravel()
    n=np.column_stack([np.bincount(ids,weights=a[:,k],minlength=len(p)) for k in range(3)])
    return (n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)).astype(np.float32)
def roughness(p,f,gate):
    a,b,deg=adj(f,len(p));n=normals(p,f)
    lap=average(p,a,b,deg)-p
    curv=np.abs(np.sum(lap*n,axis=1))
    angles=np.degrees(np.arccos(np.clip(np.sum(n[a]*n[b],axis=1),-1,1)))
    ok=(gate[a]>.5)&(gate[b]>.5)
    return {"normal_step_max_deg":float(np.max(angles[ok])) if ok.any() else None,"normal_step_p99_deg":float(np.percentile(angles[ok],99)) if ok.any() else None,"normal_step_over_5_count":int(np.count_nonzero(angles[ok]>5)),"normal_step_p95_deg":float(np.percentile(angles[ok],95)) if ok.any() else None,"normal_step_over_20_fraction":float(np.mean(angles[ok]>20)) if ok.any() else None,"normal_displacement_p95":float(np.percentile(curv[gate>.5],95)) if (gate>.5).any() else None}
def relax_zone(p,f,gate,H,passes=12,max_H=.004):
    # Multiscale curvature fairing. Work in a common continuous field
    # rather than hard on/off masks; tangential motion does not introduce
    # a new ridge along the preservation boundary.
    p=p.astype(np.float32);base=p.copy();a,b,deg=adj(f,len(p))
    g=gate.copy()
    for _ in range(4):g=average(g[:,None],a,b,deg)[:,0]
    g=np.minimum(g,gate+.25)
    for k in range(passes):
        avg=average(p,a,b,deg)
        gain=.50 if k%2==0 else -.30
        p+=gain*(avg-p)*g[:,None]
        d=p-base;length=np.linalg.norm(d,axis=1)
        p=base+d*np.minimum(1,max_H*H/np.maximum(length,1e-12))[:,None]
    return p
def hair_finish(p,f,mi,materials,head,H,explicit_zones=None):
    # Semantic labels come from registration when available. The fallback
    # protects rear detail candidates conservatively and is review-only.
    lo=head.min(0);hi=head.max(0);cy=(lo[1]+hi[1])*.5
    n=normals(p,f);a,b,deg=adj(f,len(p))
    broad=n.copy()
    for _ in range(6):broad=average(broad,a,b,deg)
    broad/=np.maximum(np.linalg.norm(broad,axis=1)[:,None],1e-9)
    angle=np.degrees(np.arccos(np.clip(np.sum(n*broad,axis=1),-1,1)))
    detail=np.clip((angle-8)/24,0,1)
    rear=np.clip((p[:,1]-cy)/(.12*H),0,1)
    mid=np.clip((hi[2]-p[:,2]-.18*H)/(.18*H),0,1)*np.clip((p[:,2]-(hi[2]-.82*H))/(.14*H),0,1)
    gate=1-.35*detail*rear*mid
    # Material classification is explicit for cloth. Protect roots and
    # thin strands using distance to the approved head and local extent.
    ribbon=[i for i,m in enumerate(materials) if m and "ribbon" in m.name.lower()]
    if ribbon:gate[np.unique(f[np.isin(mi,ribbon)])]=0
    detail_ids=[i for i,m in enumerate(materials) if m and "detail_preserve" in m.name.lower()]
    if detail_ids:
        ids=np.unique(f[np.isin(mi,detail_ids)]);gate[ids]=np.minimum(gate[ids],.42)
    dist,_=cKDTree(head).query(p,workers=2)
    gate*=np.clip((dist-.002*H)/(.009*H),0,1)
    if explicit_zones:
        for zone in explicit_zones:
            c=np.array(zone["center_H"],float)*H+(lo+hi)*.5
            r=np.array(zone["radius_H"],float)*H
            assert np.all(r>0)
            u=np.linalg.norm((p-c)/r,axis=1)
            w=np.clip((u-.75)/.25,0,1)
            if zone["role"]=="preserve":gate=np.minimum(gate,w)
    before=roughness(p,f,gate)
    q=relax_zone(p,f,gate,H,passes=72,max_H=.016)
    # Prevent smoothing into the protected head.
    d2,_=cKDTree(head).query(q,workers=2)
    bad=(d2<.003*H)&(dist>=.003*H)
    q[bad]=p[bad]
    return q,gate,{"before":before,"after":roughness(q,f,gate),"max_displacement_H":float(np.max(np.linalg.norm(q-p,axis=1))/H),"protected_vertices":int((gate<.25).sum()),"reverted_near_head":int(bad.sum()),"semantic_mask_status":"registered 3D region priors" if explicit_zones else "inferred detail candidates; not semantic approval"}
def smooth_skin(o,protected,H):
    # Skin only: exact patch boundary, nose, lip, eye and ear sockets are
    # locked. Preserve silhouette by bounding motion to 0.25% of head H.
    p=xyz(o);f=triangles(o);m=o.data
    edge=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
    e,count=np.unique(edge,axis=0,return_counts=True)
    boundary=np.unique(e[count==1]);gate=np.ones(len(p),np.float32)
    if len(boundary):
        d,_=cKDTree(p[boundary]).query(p,workers=2);gate*=np.clip(d/(.018*H),0,1)
    if len(protected):
        d,_=cKDTree(protected).query(p,workers=2);gate*=np.clip((d-.004*H)/(.018*H),0,1)
    before=roughness(p,f,gate);q=relax_zone(p,f,gate,H,passes=64,max_H=.009)
    inv=np.array(o.matrix_world.inverted().to_3x3(),np.float32)
    local=np.array([tuple(v.co) for v in m.vertices],np.float32)
    m.vertices.foreach_set("co",(local+(q-p)@inv.T).ravel());m.update()
    return {"before":before,"after":roughness(q,f,gate),"locked_boundary_vertices":int(len(boundary)),"max_displacement_H":float(np.max(np.linalg.norm(q-p,axis=1))/H)}
def seam_groups(objects,tol,exclude=None):
    # Match exact coincident patch boundary vertices only, not arbitrary
    # nearby surfaces. UV splits within a mesh are included in grouping.
    records=[];pts=[];oi=[];vi=[]
    for i,o in enumerate(objects):
        p=xyz(o);f=triangles(o)
        edges=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
        e,c=np.unique(edges,axis=0,return_counts=True);v=np.unique(e[c==1])
        if exclude is not None:v=v[~exclude(o,p[v])]
        pts.append(p[v]);oi.append(np.full(len(v),i,np.int32));vi.append(v)
    p=np.concatenate(pts);objid=np.concatenate(oi);vid=np.concatenate(vi)
    if not len(p):return []
    # KD radius matching is robust to floating-point / export rounding.
    pairs=cKDTree(p).query_pairs(tol,output_type="ndarray")
    parent=np.arange(len(p))
    def root(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for a,b in pairs:
        if objid[a]==objid[b]:continue
        a=root(a);b=root(b)
        if a!=b:parent[b]=a
    for i in range(len(parent)):parent[i]=root(i)
    order=np.argsort(parent);split=np.split(order,np.flatnonzero(np.diff(parent[order]))+1)
    return [[(int(objid[j]),int(vid[j])) for j in group] for group in split if len(set(objid[group]))>1]
def synchronize_shapes(objects,names,groups):
    max0=0.;max1=0.;n=0
    inv=[o.matrix_world.inverted() for o in objects]
    for name in names:
        for group in groups:
            vals=[objects[i].matrix_world@objects[i].data.shape_keys.key_blocks[name].data[j].co for i,j in group]
            avg=sum(vals[1:],vals[0].copy())/len(vals)
            max0=max(max0,max((v-avg).length for v in vals))
            for i,j in group:objects[i].data.shape_keys.key_blocks[name].data[j].co=inv[i]@avg
            vals=[objects[i].matrix_world@objects[i].data.shape_keys.key_blocks[name].data[j].co for i,j in group]
            max1=max(max1,max((v-avg).length for v in vals));n+=len(group)
    return {"boundary_groups":len(groups),"corrected_frame_vertices":n,"max_gap_before":max0,"max_gap_after":max1}
