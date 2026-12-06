"""Target-only local patch reconstruction, before UV and shape keys.
Real Blender BMesh edge subdivision, local triangulation and edge re-layout,
followed by source-constrained regularized surface fitting. No donor geometry.
"""
import bpy,bmesh,numpy as np
from scipy.sparse import coo_matrix,diags
from mathutils import Vector

def coords(me):
    v=np.empty(len(me.vertices)*3,dtype=np.float32)
    me.vertices.foreach_get("co",v)
    return v.reshape(-1,3).astype(float)

def topology(me):
    return {"vertices":len(me.vertices),"edges":len(me.edges),"faces":len(me.polygons)}

def measure(me):
    bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    vals=[];lengths=[]
    for e in bm.edges:
        if e.is_manifold:
            l=e.calc_length()
            if l>1e-7:
                vals.append(abs(e.calc_face_angle(0.0)))
                lengths.append(l)
    bad=sum(not e.is_manifold for e in bm.edges)
    vol=abs(bm.calc_volume(signed=True))
    bm.free()
    v=np.asarray(vals);w=np.asarray(lengths)
    if not len(v):raise ValueError("empty surface angle metrics")
    # Edge-length-weighted normal jump, in radians, and 95th percentile.
    return {"mean_dihedral":float(np.average(v,weights=w)),"p95_dihedral":float(np.percentile(v,95)),"nonmanifold_edges":int(bad),"volume":float(vol),**topology(me)}

def region(v,d,landmarks,mode):
    # Localize reprojection residuals and anatomically meaningful transition patches.
    x,y,z=v.T
    jz=landmarks["chin"][1];ez=(landmarks["eye_L"][1]+landmarks["eye_R"][1])/2
    mag=np.linalg.norm(d,axis=1)
    if mode=="jaw_neck":
        mask=(z>max(.05,jz-.36))&(z<jz+.19)
    elif mode=="cheek_temple":
        mask=(z>jz+.10)&(z<ez+.22)&(abs(x)>.14)&(y<.30)
    else:
        mask=(mag>=max(.005,float(np.percentile(mag,82))))&(z>.04)&(z<1.98)
    return mask

def rebuild(ob,delta,landmarks,mode,budget,source_delta,cuts=1,gain=.22,fair=.40,steps=12,mask_override=None):
    budget()
    me=ob.data.copy();v=coords(me);mask=region(v,delta,landmarks,mode) if mask_override is None else np.asarray(mask_override,bool)
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.verts.index_update()
    # Split long interior edges in the selected patch, not the whole head.
    edges=[e for e in bm.edges if all(mask[q.index] for q in e.verts)]
    if not edges:
        bm.free();bpy.data.meshes.remove(me);return None,{}
    limit=float(np.percentile([e.calc_length() for e in edges],15 if cuts>=2 else 55))
    selected=[e for e in edges if e.calc_length()>=limit]
    bmesh.ops.subdivide_edges(bm,edges=selected,cuts=cuts,use_grid_fill=True)
    bm.verts.index_update();bm.verts.ensure_lookup_table()
    # Re-triangulate only the patch including newly created vertices and optimize diagonals.
    vv=np.array([tuple(q.co) for q in bm.verts])
    # Region is recomputed in original coordinates using nearest old sample residual.
    from scipy.spatial import cKDTree
    near=cKDTree(v).query(vv,k=1)[1]
    inside=mask[near]
    patch=[f for f in bm.faces if all(inside[q.index] for q in f.verts)]
    before_patch_count=len(patch)
    tri=bmesh.ops.triangulate(bm,faces=patch,quad_method="BEAUTY",ngon_method="BEAUTY")
    faces=[f for f in tri.get("faces",[]) if f.is_valid and len(f.verts)==3]
    inner=[e for e in bm.edges if e.is_manifold and all(inside[q.index] for q in e.verts) and all(len(f.verts)==3 for f in e.link_faces)]
    if faces and inner:bmesh.ops.beautify_fill(bm,faces=faces,edges=inner)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    v=coords(me);nearest=cKDTree(coords(ob.data)).query(v,k=1)[1]
    active=mask[nearest].astype(float)
    e=np.array([tuple(q.vertices) for q in me.edges],dtype=int)
    rr=np.r_[e[:,0],e[:,1]];cc=np.r_[e[:,1],e[:,0]]
    adj=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(v),len(v))).tocsr()
    adj=diags(1/np.maximum(1,np.asarray(adj.sum(axis=1)).ravel()))@adj
    # Preserve fixed exterior; taper the transition across the patch border.
    wt=active.copy()
    for i in range(4):wt=np.minimum(active,.5*wt+.5*(adj@wt))
    origin=v.copy()
    for i in range(steps):
        budget()
        d=source_delta(v)
        for j in range(5):d=.3*d+.7*(adj@d)
        lap=adj@v-v
        v+=wt[:,None]*(gain*d+fair*lap)
        shift=v-origin
        shift*=np.minimum(1,.045/np.maximum(np.linalg.norm(shift,axis=1),1e-9))[:,None]
        v=origin+shift
    me.vertices.foreach_set("co",np.asarray(v,dtype=np.float32).ravel())
    for f in me.polygons:f.use_smooth=True
    me.update()
    return me,{"region":mode,"cuts":cuts,"gain":gain,"fair":fair,"split_edges":len(selected),"retriangulated_faces":before_patch_count,"affected_vertices":int(active.sum()),"max_displacement":float(np.linalg.norm(v-origin,axis=1).max())}
