"""Character-independent, calibrated multi-view dense correspondence fitting.
This is a fitting stage, NOT an image generator, renderer, or complete GLB exporter.
Input: NPZ vertices [N,3] metres, faces [F,3], projections [V,2,4],
view [K], vertex [K], uv [K,2], region [K] (strings), optional confidence [K].
Correspondences must be independently measured, visible, and calibrated; never use
an existing mesh render as target. Synthetic tests are not character validation.
"""
import argparse, hashlib, json, os
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, eye, kron, vstack
from scipy.sparse.linalg import lsqr


def atomic(path, data):
    path = Path(path); tmp = path.with_name(path.name + '.tmp')
    with tmp.open('wb') as f: f.write(data)
    os.replace(tmp, path)


def fit(source, out, iterations=100, smooth=0.1, ridge=0.02, tolerance_px=0.01):
    source, out = Path(source), Path(out); out.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    params = dict(smooth=smooth, ridge=ridge, tolerance_px=tolerance_px)
    with np.load(source, allow_pickle=False) as d:
        x0 = d['vertices'].astype(float); f = d['faces'].astype(int)
        p = d['projections'].astype(float); v = d['view'].astype(int)
        j = d['vertex'].astype(int); uv = d['uv'].astype(float)
        region = d['region'].astype(str); w = d['confidence'].astype(float) if 'confidence' in d else np.ones(len(j))
    n, k = len(x0), len(j)
    if (x0.shape != (n,3) or f.ndim != 2 or f.shape[1] != 3 or p.ndim != 3 or p.shape[1:] != (2,4)
        or v.shape != (k,) or uv.shape != (k,2) or region.shape != (k,) or w.shape != (k,)
        or not n or not k or not len(f) or len(p)<2 or np.any(f<0) or np.any(f>=n)
        or np.any(j<0) or np.any(j>=n) or np.any(v<0) or np.any(v>=len(p))
        or not all(np.isfinite(z).all() for z in (x0,p,uv,w)) or np.any(w<=0) or np.any(w>1)):
        raise ValueError('invalid observations or topology')
    if len(np.unique(v))<2 or np.linalg.matrix_rank(p[np.unique(v),:,:3].reshape(-1,3))<3:
        raise ValueError('insufficient independent calibrated views')
    a = p[v,:,:3]; b = p[v,:,3]
    # Every view and every anatomical region gets its own protected score.
    groups = {(int(i),str(r)): np.flatnonzero((v==i)&(region==r)) for i,r in set(zip(v,region))}
    def residual(x): return np.einsum('kij,kj->ki',a,x[j])+b-uv
    def scores(x):
        e = np.linalg.norm(residual(x),axis=1)
        return {f'{i}:{r}':float(np.sqrt(np.average(e[g]**2,weights=w[g]))) for (i,r),g in sorted(groups.items())}
    def normals(x): return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
    norm0 = normals(x0); area0 = np.linalg.norm(norm0,axis=1)
    if np.any(area0<=1e-15): raise ValueError('degenerate input triangle')
    # Sparse edge-difference regularizer; preserves local shape and original topology.
    edges = np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    ne=len(edges); er=np.repeat(np.arange(ne),2)
    E=coo_matrix((np.tile([1.,-1.],ne),(er,edges.ravel())),shape=(ne,n)).tocsr()
    L=kron(E,eye(3),format='csr')
    # Normalize per-view projection scale to prevent image resolution bias in solving.
    scale=np.maximum(np.linalg.norm(a,axis=2).mean(axis=1),1e-9)
    rw=np.sqrt(w)/scale
    rows=np.repeat(np.arange(2*k),3); cols=np.repeat(j,6)*3+np.tile(np.arange(3),2*k)
    A=coo_matrix(((a*rw[:,None,None]).ravel(),(rows,cols)),shape=(2*k,3*n)).tocsr()
    M=vstack([A,smooth*L,ridge*eye(3*n)],format='csr')
    x=x0.copy(); baseline=scores(x); history=[]; start=0
    cp=out/'checkpoint.json'
    if cp.exists():
        c=json.loads(cp.read_text())
        if c['input_sha256']!=digest or c['parameters']!=params: raise ValueError('checkpoint input/parameters mismatch')
        x=np.array(c['vertices']); history=c['history']; start=len(history)
    old=scores(x)
    for step in range(start,iterations):
        # Re-solve from accepted state; line search, reject all view/region regressions.
        rhs=np.r_[(-residual(x)*rw[:,None]).ravel(),-smooth*(L@(x-x0).ravel()),-ridge*(x-x0).ravel()]
        delta=lsqr(M,rhs,atol=1e-10,btol=1e-10,iter_lim=300)[0].reshape(n,3)
        alpha=2.**(-(step % 12)); y=x+alpha*delta
        nn=normals(y); area=np.linalg.norm(nn,axis=1)
        geometry=bool(np.all(area>=0.15*area0) and np.all(np.einsum('ij,ij->i',nn,norm0)>0))
        new=scores(y)
        # Strict no-regression against previous accepted model (numerical tolerance only).
        accepted=geometry and all(new[g]<=min(old[g],baseline[g])+tolerance_px for g in old) and sum(new.values())<sum(old.values())-1e-8
        history.append(dict(step=step+1,alpha=alpha,accepted=bool(accepted),geometry_ok=geometry,proposed_scores_px=new))
        if accepted: x=y; old=new
        atomic(cp,json.dumps(dict(input_sha256=digest,parameters=params,vertices=x.tolist(),history=history),allow_nan=False).encode())
        if np.max(np.abs(delta))<1e-9: break
    tmp=out/'fitted.tmp.npz'; np.savez_compressed(tmp,vertices=x,faces=f); os.replace(tmp,out/'fitted.npz')
    audit=dict(input_sha256=digest,observations=k,view_count=len(np.unique(v)),region_count=len(np.unique(region)),candidate_evaluations=len(history),accepted_candidates=sum(h['accepted'] for h in history),independent_image_renders=0,baseline_rms_px=baseline,final_rms_px=scores(x),releaseApproved=False,limitations=['correspondence fit only','no visibility inference or silhouette rasterization','no self-intersection check','no texture, hair or morph regeneration','no character approval'])
    atomic(out/'audit.json',json.dumps(audit,indent=2,allow_nan=False).encode()); return audit

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('out'); p.add_argument('--iterations',type=int,default=100); a=p.parse_args()
    if not 1<=a.iterations<=1000000: p.error('iterations must be 1..1000000')
    print(json.dumps(fit(a.source,a.out,a.iterations),indent=2))
