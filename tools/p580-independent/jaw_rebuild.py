"""Locally fit the mandibular surface to measured horizontal silhouettes."""
import numpy as np
import scipy.sparse as sp
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates, median_filter

def rebuild(obj, views):
    mesh=obj.data
    x=np.array([tuple(v.co) for v in mesh.vertices],dtype=float)
    base=x.copy()
    lo=x.min(0); span=np.maximum(x.max(0)-lo,1e-8)
    q=(x-lo)/span
    # Front lower face, excluding lips, ears and the neck attachment plane.
    w=np.clip((.43-q[:,2])/.10,0,1)*np.clip((q[:,2]-.07)/.10,0,1)*np.clip((.72-q[:,1])/.25,0,1)
    edges=np.array([tuple(e.vertices) for e in mesh.edges])
    a=sp.csr_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(x),len(x)))
    deg=np.maximum(np.asarray(a.sum(1)).ravel(),1)
    ids=np.flatnonzero(w>0)
    if not len(ids): return {"status":"blocked","reason":"empty jaw region"}
    local_a=a[ids]
    refs=[]
    for name in ("front","left","right","front_left","front_right"):
        if name not in views: continue
        v=views[name]; p=v["projection"]; m=v.get("raw_mask",v["mask"])>0
        scale=np.linalg.norm(p[0,:3])
        sdf=gaussian_filter((distance_transform_edt(m)-distance_transform_edt(~m))/scale,max(1,scale*.0015))
        gy,gx=np.gradient(sdf)
        refs.append((p,sdf,gx,gy))
    if len(refs)<3: return {"status":"blocked","reason":"insufficient jaw views"}
    for _ in range(60):
        lap=(local_a@x)/deg[ids,None]-x[ids]
        force=np.zeros((len(ids),3)); count=np.zeros(len(ids))
        for p,sdf,gx,gy in refs:
            uv=x[ids]@p[:,:3].T+p[:,3]; ij=[uv[:,1],uv[:,0]]
            d=map_coordinates(sdf,ij,order=1,mode="nearest")
            g=np.stack([map_coordinates(gx,ij,order=1,mode="nearest"),map_coordinates(gy,ij,order=1,mode="nearest")],1)@p[:,:3]
            # Pull near-contour vertices toward the measured jaw, not interior vertices.
            active=d<.0015
            force[active]+=-np.clip(d[active],-.002,.002)[:,None]*g[active]/np.maximum(np.linalg.norm(g[active],axis=1)[:,None],1e-8)
            count+=active
        step=w[ids,None]*(.45*lap+.35*force/np.maximum(count[:,None],1))
        x[ids]+=step
        if np.max(np.linalg.norm(step,axis=1))<.00001: break
        delta=x-base
        x=base+delta*np.minimum(1,.008/np.maximum(np.linalg.norm(delta,axis=1),1e-9))[:,None]
    # Remove isolated downward spikes using a robust local surface estimate.
    neighbors=[a.indices[a.indptr[i]:a.indptr[i+1]] for i in ids]
    # Broad lower-envelope test catches multi-vertex bumps missed by one-ring median.
    from scipy.ndimage import median_filter
    for name in ('left','right'):
        if name not in views: continue
        p=views[name]['projection']; scale=np.linalg.norm(p[0,:3]); uv=x@p[:,:3].T+p[:,3]
        col=np.rint(uv[:,0]).astype(int); col-=col.min(); envelope=np.full(col.max()+1,-np.inf)
        np.maximum.at(envelope,col,uv[:,1]); valid=np.isfinite(envelope)
        if valid.sum()<5: continue
        envelope=np.interp(np.arange(len(envelope)),np.flatnonzero(valid),envelope[valid])
        k=max(5,int(scale*.009)|1); target=median_filter(envelope,size=k,mode='nearest')
        excess=np.maximum(uv[ids,1]-target[col[ids]],0)/scale
        active=(w[ids]>.15)&(excess>.00025)
        x[ids[active],2]+=np.minimum(excess[active],.004)
    for _ in range(12):
        med=np.array([np.median(x[n],axis=0) if len(n) else x[i] for i,n in zip(ids,neighbors)])
        residual=med-x[ids]
        active=(w[ids]>.15)&(residual[:,2]>.00035)
        if not active.any(): break
        x[ids[active]]+=residual[active]*.65
    # Record local projected excess before and after; not a global silhouette score.
    diagnostics=[]
    for p,sdf,gx,gy in refs:
        def excess(points):
            uv=points@p[:,:3].T+p[:,3]
            d=map_coordinates(sdf,[uv[:,1],uv[:,0]],order=1,mode="nearest")
            return float(np.maximum(-d[w>.15],0).max()) if np.any(w>.15) else 0.
        diagnostics.append({"before_max_excess_m":excess(base),"after_max_excess_m":excess(x)})
    mesh.vertices.foreach_set("co",x.astype(np.float32).ravel()); mesh.update()
    return {"status":"candidate","views":len(refs),"local_excess":diagnostics,"affected_vertices":int((w>0).sum()),"max_displacement":float(np.linalg.norm(x-base,axis=1).max())}
