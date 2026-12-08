"""P434: trace independent continuous front locks before surface generation.
Retain source hashes, accepted head/face checkpoints and existing quality gates.
First trial of a curve-based fringe; other groom parts retain P433 construction."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
p=D/"p417_groom_trial.py"
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:120],s.count(old))
    s=s.replace(old,new,1)
replace('    parts=[];movable={}', '''    # Trace the visible long locks in the registered native source rows.
    # Unlike voxel intersection, a missing observation cannot cut a lock
    # into disconnected fragments. All interpolation remains inferred.
    def runs(row):
        q=np.flatnonzero(np.diff(np.r_[False,row,False].astype(np.int8)))
        return [(int(a),int(b)) for a,b in zip(q[::2],q[1::2]) if b-a>=2]
    def continuous_lock(k):
        sign=-1 if k==2 else 1
        vf=views["front"]
        vs=views["right90" if sign<0 else "left90"]
        fm=vf["mask"]&~vf["ribbon"]
        sm=vs["mask"]&~vs["ribbon"]
        ids=np.argwhere(label==k)
        if len(ids)<20:return None
        seed=np.column_stack((xs[ids[:,0]],ys[ids[:,1]],zs[ids[:,2]]))
        # Use the upper observed fringe as root and walk down the actual
        # frontal image, retaining the inner visible lock on each side.
        root_z=float(np.quantile(seed[:,2],.98))
        roots=seed[seed[:,2]>=root_z-.035]
        prev=np.median(roots[:,:2],axis=0)
        levels=np.arange(root_z,max(float(zs[0]),.03)-step/2,-step)
        obs=[];missing=0;started=False
        for z0 in levels:
            fy=int(round(vf["top"]+(1-z0)*vf["h"]))
            sy=int(round(vs["top"]+(1-z0)*vs["h"]))
            if not (0<=fy<fm.shape[0] and 0<=sy<sm.shape[0]):break
            # A faint antialiased hair edge remains a valid observation
            # if adjacent to the chroma-key foreground; never use blue bow.
            fr=[]
            for a,b in runs(fm[fy]):
                lo,hi=(a-vf["cx"])/vf["h"],(b-vf["cx"])/vf["h"]
                lo,hi=(max(lo,.018),hi) if sign>0 else (lo,min(hi,-.018))
                if hi-lo<.003:continue
                if z0<.66 and hi-lo>.16:
                    # Follow the inner strand within a broader hair run.
                    if sign>0:hi=min(hi,lo+.11)
                    else:lo=max(lo,hi-.11)
                c=(lo+hi)/2
                if abs(c-prev[0])<.085:fr.append((abs(c-prev[0]),c,(hi-lo)/2))
            sr=[]
            for a,b in runs(sm[sy]):
                u0,u1=(a-vs["cx"])/vs["h"],(b-vs["cx"])/vs["h"]
                u0*=vs["axis"][1];u1*=vs["axis"][1]
                lo,hi=sorted((u0,u1))
                hi=min(hi,.07)
                if hi-lo<.003:continue
                # Select the continuation closest to the established depth,
                # bounded by actual side-image support.
                center=float(np.clip(prev[1],lo,hi))
                if abs(center-prev[1])<.10:
                    sr.append((abs(center-prev[1]),center,min(.037,(hi-lo)/2)))
            if not fr or not sr:
                missing+=1
                if missing>12 and started:break
                continue
            missing=0;started=True
            _,xx,rx=min(fr,key=lambda a:a[0])
            _,yy,ry=min(sr,key=lambda a:a[0])
            prev=np.array([xx,yy])
            obs.append((xx,yy,z0,float(np.clip(rx,.002,.080)),float(np.clip(ry,.003,.037))))
        if len(obs)<9:return None
        raw=np.array(obs)
        # Interpolate bounded observation gaps and smooth the centerline,
        # never independently delete a slice of the hair.
        z=np.linspace(raw[0,2],raw[-1,2],max(18,round((raw[0,2]-raw[-1,2])/.004)+1))
        q=np.column_stack([np.interp(z,raw[::-1,2],raw[::-1,j]) for j in (0,1,3,4)])
        q=ndi.gaussian_filter1d(q,1.8,axis=0,mode="nearest")
        centers=np.column_stack((q[:,:2],z))
        # Taper the terminal 12% to a narrow, rounded tip.
        t=np.linspace(0,1,len(z));taper=np.minimum(1.,np.maximum(.10,(1-t)/.12))
        radii=q[:,2:]*taper[:,None]
        vv=[];ff=[];sides=16
        for i,c0 in enumerate(centers):
            tangent=centers[min(i+1,len(z)-1)]-centers[max(0,i-1)]
            tangent/=max(np.linalg.norm(tangent),1e-9)
            ex=np.array([1.,0,0]);ex-=tangent*np.dot(ex,tangent)
            ex/=max(np.linalg.norm(ex),1e-9)
            ey=np.cross(tangent,ex)
            for j in range(sides):
                a=2*math.pi*j/sides
                vv.append(c0+ex*radii[i,0]*math.cos(a)+ey*radii[i,1]*math.sin(a))
        for i in range(len(z)-1):
            for j in range(sides):
                a=i*sides+j;b=i*sides+(j+1)%sides
                ff.append((a,b,b+sides,a+sides))
        ff.extend([tuple(range(sides-1,-1,-1)),tuple(range((len(z)-1)*sides,len(z)*sides))])
        A.setdefault("p434_lock_traces",{})[names[k]]={"observed_rows":len(raw),"root_xyz":centers[0].tolist(),"tip_xyz":centers[-1].tolist(),"centerline":centers.tolist(),"radii":radii.tolist(),"max_observation_gap_head_units":float(np.max(abs(np.diff(raw[:,2])))),"continuous_ring_count":len(z),"geometry":"single connected capped tapered sweep","depth_inferred":True}
        return np.array(vv),ff
    parts=[];movable={}''')
replace('        vv,ff,_,_=marching_cubes(field,level=.35,spacing=(step,step,step),allow_degenerate=False)\n        vv+=np.array([xs[0],ys[0],zs[0]])', '''        traced=continuous_lock(k) if k in (2,3) else None
        if traced is not None:
            vv,ff=traced
        else:
            vv,ff,_,_=marching_cubes(field,level=.35,spacing=(step,step,step),allow_degenerate=False)
            vv+=np.array([xs[0],ys[0],zs[0]])
        # Preserve continuous topology through the later clearance pass.
        # Existing crown, braid, bun, nape and ribbon remain independent
        # P433 meshes, not yet individually swept strands.''')
replace('        mesh=bpy.data.meshes.new("Hair_"+name);mesh.from_pydata(vv.tolist(),[],ff.tolist());mesh.update()', '''        mesh=bpy.data.meshes.new("Hair_"+name);mesh.from_pydata(vv.tolist(),[],[list(f) for f in ff]);mesh.update()''')
replace('    assert len(parts)>=5,"insufficient separated groom components"', '''    assert len(parts)>=5,"insufficient separated groom components"
    # Measure actual connected mesh components and report unrooted pieces.
    # Do not delete narrow geometry to force a passing count.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for ob in parts:
        ed=np.array([tuple(e.vertices) for e in ob.data.edges],int)
        assert len(ed)>0
        n=len(ob.data.vertices)
        graph=coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(n,n)).tocsr()
        count,labels0=connected_components(graph,directed=False)
        A["parts"][ob.name.removeprefix("Character_hair_")]["connected_components"]=int(count)
        A["parts"][ob.name.removeprefix("Character_hair_")]["component_vertex_counts"]=sorted(np.bincount(labels0).tolist(),reverse=True)
    A["p434_continuous_fringe_pass"]=all(n in A.get("p434_lock_traces",{}) and A["parts"][n]["connected_components"]==1 for n in ("fringe_L","fringe_R"))
    A["p434_limitations"]=["Front locks use continuous source-traced sweeps; remaining parts retain P433 geometry.","Root attachment and individual braid strands require additional visual verification.","No quality or collision gate is lowered."]
    save()''')
replace('    if not all(A["checks"][n] for n in ("four_horizontal_hair_iou_95","all_requested_parts","sampled_nonzero_sway_clear","attached_mask_proxy_95","polar_proxy_95")):', '    A["checks"]["continuous_fringe"]=A["p434_continuous_fringe_pass"];save()\n    if not all(A["checks"][n] for n in ("four_horizontal_hair_iou_95","all_requested_parts","sampled_nonzero_sway_clear","attached_mask_proxy_95","polar_proxy_95","continuous_fringe")):')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P434 continuous source-traced fringe sweeps and topology checks installed")
