"""P410 pre-UV contact constraints for modular mesh hair.
Inspired by surface attachment, constrained Laplacian deformation and
thickness-aware contact literature. Not a full ARAP or IPC/CCD solver.
"""
import time,json
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import factorized

_CACHE={}
MOVING=("sideburn","ear_back","ribbon","nape","rear_base")
ROOTED=("sideburn","ear_back","fringe","ear_cover","nape","ribbon","braid")
def points(ob):
    return np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices],float)
def write(ob,p):
    inv=ob.matrix_world.inverted()
    ob.data.vertices.foreach_set("co",np.array([tuple(inv@Vector(q)) for q in p],np.float32).ravel());ob.data.update()
def geometry(ob,evaluated=False):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else ob
    m=ev.to_mesh() if evaluated else ob.data
    try:
        m.calc_loop_triangles()
        p=np.array([tuple(ev.matrix_world@v.co) for v in m.vertices],float)
        f=np.array([tuple(t.vertices) for t in m.loop_triangles],int)
        return p,f
    finally:
        if evaluated:ev.to_mesh_clear()
def bvh(p,f):
    return BVHTree.FromPolygons([Vector(v) for v in p],f.tolist(),all_triangles=True)
def signed(tree,p):
    h,n,_,d=tree.find_nearest(Vector(p))
    if h is None:return 1.,None,1.
    return float((Vector(p)-h).dot(n)),np.array(n),float(d)
def face_surfaces(skin):
    # The continuous skin is the main collision proxy; the actual visible
    # independent ear/neck patches are included when present.
    return [skin]+[o for o in bpy.context.scene.objects if o.type=="MESH" and o!=skin and o.name.startswith("Character_") and any(x in o.name.lower() for x in ("ear_l","ear_r","neck")) and not "hair" in o.name.lower()]
def trees(skin,evaluated=False):
    return [(o.name,bvh(*geometry(o,evaluated))) for o in face_surfaces(skin) if len(o.data.polygons)]
def overlaps(p,f,free,targets):
    hf=f[np.all(free[f],axis=1)]
    if not len(hf):return 0
    h=bvh(p,hf);return sum(len(h.overlap(t)) for _,t in targets)
def envelope(skin):
    anim=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.data.shape_keys]
    names=("joy","anger","surprise","A","O","I")
    result=[("neutral",trees(skin,True))]
    for n in names:
        for o in anim:
            for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=float(k.name==n)
        bpy.context.view_layer.update();result.append((n,trees(skin,True)))
    for o in anim:
        for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=0.
    bpy.context.view_layer.update()
    return result
def prepare(meshes,skin,params,phase):
    start=time.monotonic();key=skin.as_pointer();cached=key in _CACHE
    if not cached:_CACHE[key]=envelope(skin)
    env=_CACHE[key];neutral=env[0][1];base=neutral[0][1]
    bun=next(o for o in meshes if "rear_hair_bun" in o.name)
    growth=next(o for o in meshes if "growth_surface" in o.name)
    out={"phase":phase,"pose_envelope":[n for n,_ in env],"pose_envelope_cache_hit":cached,"parts":{}}
    for ob in meshes:
        p,f=geometry(ob);orig=p.copy();t=np.asarray(params[ob]).reshape(-1);assert len(t)==len(p)
        ed=np.array([tuple(e.vertices) for e in ob.data.edges],int)
        assert len(ed) and len(f)
        aa,bb=np.concatenate([ed,ed[:,::-1]]).T
        graph=sparse.csr_matrix((np.ones(len(aa)),(aa,bb)),shape=(len(p),len(p)))
        nc,labels=connected_components(graph,directed=False)
        deg=np.asarray(graph.sum(axis=1)).ravel()
        lap=sparse.eye(len(p),format="csr")-sparse.diags(1/np.maximum(1,deg))@graph
        # Factor once per mesh. Regularize displacement, not the geometry,
        # so swept sections retain their original detail and thickness.
        root=t<=.08
        movable=any(x in ob.name for x in MOVING)
        rooted=any(x in ob.name for x in ROOTED)
        free=t>.12 if rooted or "rear_base" in ob.name or "crown" in ob.name else np.ones(len(p),bool)
        anchors=[]
        if rooted:
            target=base if "ribbon" not in ob.name else bvh(*geometry(bun))
            if "braid" in ob.name:target=bvh(*geometry(growth))
            for ci in range(nc):
                ids=np.flatnonzero((labels==ci)&root)
                if not len(ids):continue
                c=p[ids].mean(axis=0);h,n,_,d=target.find_nearest(Vector(c))
                if h is None:continue
                # Fix each separate guide root, not only a part centroid.
                delta=np.array(h+n*.002)-c
                if d>.006 and d<.09:
                    select=labels==ci
                    w=np.clip(1-t[select]/.28,0,1)**2
                    p[select]+=w[:,None]*delta
                c2=p[ids].mean(axis=0);_,_,_,after=target.find_nearest(Vector(c2))
                anchors.append({"component":int(ci),"before":float(d),"after":float(after)})
        # Neutral and sampled facial poses, with extra thickness allowance
        # on moving locks. Fast nearest-surface tests only within a local
        # band, avoiding hidden back-surface normals far from the scalp.
        before=overlaps(p,f,free,neutral)
        margin=.004 if movable else .002
        targets=[tr for _,ts in (env if movable else env[:1]) for _,tr in ts]
        w=np.where(root&rooted,80.,1.)
        M=(sparse.diags(w)+.9*(lap.T@lap)).tocsc()
        solve=factorized(M)
        ids=np.flatnonzero(free)
        def correction(q):
            d=np.zeros_like(q);bad=0
            for j in ids:
                best=0.;vec=None
                for tr in targets:
                    cl,n,dist=signed(tr,q[j])
                    if n is not None and dist<.075 and margin-cl>best:
                        best=margin-cl;vec=n
                if best>0:
                    d[j]=vec*min(.018,best);bad+=1
            return d,bad
        hist=[]
        for it in range(4):
            d,bad=correction(p);hist.append(int(bad))
            if not bad:break
            rhs=w[:,None]*d
            step=np.column_stack([solve(rhs[:,k]) for k in range(3)])
            step[root&rooted]=0.
            q=p+step
            # Local deformation cap rather than unconstrained vertex push.
            old=np.linalg.norm(orig[ed[:,0]]-orig[ed[:,1]],axis=1)
            new=np.linalg.norm(q[ed[:,0]]-q[ed[:,1]],axis=1)
            good=old>1e-6
            strain=float(np.quantile(abs(np.log(np.maximum(new[good],1e-8)/old[good])),.95)) if good.any() else 0.
            if strain>.65:break
            p=q
        _,remaining=correction(p)
        after=overlaps(p,f,free,neutral)
        write(ob,p)
        out["parts"][ob.name]={"component_count":int(nc),"anchors":anchors,"free_triangle_intersections_before":before,"free_triangle_intersections_after":after,"envelope_margin_deficits":int(remaining),"iterations":hist,"isolated_vertices":int((deg==0).sum()),"max_displacement":float(np.max(np.linalg.norm(p-orig,axis=1)))}
    bpy.context.view_layer.update()
    out["triangle_pairs_after"]=sum(v["free_triangle_intersections_after"] for v in out["parts"].values())
    out["anchor_failures"]=sum(a["after"]>.012 for v in out["parts"].values() for a in v["anchors"])
    out["seconds"]=time.monotonic()-start
    out["scope"]="BVH triangle overlap on free faces, nearest-surface offset sampled facial envelope; no full continuous collision guarantee"
    return out

def dynamic_check(meshes,skin,params):
    # Check actual evaluated GLB-bound rig and morphs, including combined
    # poses and intermediate clip frames, without altering rest geometry.
    sc=bpy.context.scene;rig=next(o for o in sc.objects if o.type=="ARMATURE" and "hair_root" in o.data.bones)
    anim=[o for o in sc.objects if o.type=="MESH" and o.data.shape_keys]
    blocks=[rig]+[o.data.shape_keys for o in anim]
    saved=[(o,o.animation_data.action) for o in blocks if o.animation_data and o.animation_data.action]
    for o,a in saved:o.animation_data.action=None
    moving=[o for o in meshes if any(x in o.name for x in MOVING)]
    def setpose(n,s,scale):
        for o in anim:
            for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=float(k.name==n)
        for ob in moving:
            for i in range(3):
                b=rig.pose.bones.get(ob.name+"_sway_"+str(i))
                if b:b.rotation_mode="XYZ";b.rotation_euler=(0,0,s*scale*(.025+.018*i))
        bpy.context.view_layer.update()
    def measure(n,s,scale):
        setpose(n,s,scale);ts=trees(skin,True);counts={}
        for ob in moving:
            p,f=geometry(ob,True);t=np.asarray(params[ob]).reshape(-1)
            if len(t)!=len(p):raise RuntimeError("evaluated topology changed: "+ob.name)
            counts[ob.name]=overlaps(p,f,t>.30,ts)
        return counts
    trials=[];chosen=None
    poses=[(None,0.),("A",0.),("joy",0.),("anger",0.),("surprise",0.),("O",0.)]+[(n,s) for n in (None,"A","joy") for s in (-1.,-.5,.5,1.)]
    for scale in (1.,.65,.35):
        records={}
        for n,s in poses:records[str(n)+":"+str(s)]=measure(n,s,scale)
        total=sum(sum(q.values()) for q in records.values())
        trials.append({"amplitude_scale":scale,"triangle_pairs":total,"poses":records})
        if total==0:chosen=scale;break
    # Never claim collision-free merely by freezing all movement.
    if chosen is None:chosen=min(trials,key=lambda q:q["triangle_pairs"])["amplitude_scale"]
    setpose(None,0.,chosen)
    for o,a in saved:o.animation_data.action=a
    # Rescale only hair sway channels, preserving face actions and timing.
    if rig.animation_data and rig.animation_data.action:
        for fc in rig.animation_data.action.fcurves:
            if "_sway_" in fc.data_path and "rotation_euler" in fc.data_path:
                for k in fc.keyframe_points:
                    k.co.y*=chosen;k.handle_left.y*=chosen;k.handle_right.y*=chosen
    sc.frame_set(sc.frame_start);bpy.context.view_layer.update()
    return {"trials":trials,"selected_amplitude_scale":chosen,"sampled_triangle_clear":next(q["triangle_pairs"] for q in trials if q["amplitude_scale"]==chosen)==0,"continuous_ccd":False,"scope":"sampled simultaneous morph+sway, free hair triangles against evaluated skin/ear/neck"}
