"""Blender native BVH self-overlap check on exact serialized effective geometry.
Counts nonadjacent triangle pairs, filtering old welded seams and contacts of
direct neighbours. Head and individual hair strands only, not interstrand/body
collision or pose certificate. New pair counts explicitly identified.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

p=argparse.ArgumentParser();p.add_argument('fixture');p.add_argument('out');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
f=np.load(a.fixture);result={}
def pairs(v,t,weld):
    tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True,epsilon=0.)
    q=tree.overlap(tree);out=set()
    for i,j in q:
        if i>=j:continue
        if np.intersect1d(weld[t[i]],weld[t[j]],assume_unique=False).size:continue
        out.add((i,j))
    return out
def audit(v,w,t):
    # old coincident seam vertices treated as neighbours in both models.
    _,ids=np.unique(np.rint(v/1e-7).astype(np.int64),axis=0,return_inverse=True)
    x=pairs(v,t,ids);y=pairs(w,t,ids)
    return {'before_pairs':len(x),'after_pairs':len(y),'new_pairs':len(y-x),'resolved_pairs':len(x-y),
            'new_pair_examples':sorted(y-x)[:12]}
for k in f.files:
    if not k.endswith('__old'):continue
    n=k[:-5];v,w,t=f[k],f[n+'__new'],f[n+'__tri']
    if n=='ContinuousBody':
        result[n]=audit(v,w,t)
    else:
        # Original verified physical V6 strand topology = 27 rings x7 slots.
        if len(v)%189 or np.any(np.ptp(t//189,axis=1)):raise ValueError(n)
        r={x:0 for x in ('before_pairs','after_pairs','new_pairs','resolved_pairs')};new_strands=[]
        for strand in range(len(v)//189):
            a0=strand*189;t0=t[t[:,0]//189==strand]-a0
            z=audit(v[a0:a0+189],w[a0:a0+189],t0)
            for x in r:r[x]+=z[x]
            if z['new_pairs']:new_strands.append((strand,z['new_pairs']))
        result[n]={**r,'strands':len(v)//189,'new_overlap_strands':new_strands[:30]}
r={'source_sha256':str(f['source_sha']),'candidate_sha256':str(f['candidate_sha']),'checks':result,
   'method':'Blender BVHTree overlap, exclude shared/welded vertices; no claim of exact volumetric collision certification','approved':False,'scope':'head and each individual physical hair strand; relative old/new'}
Path(a.out).write_text(json.dumps(r,indent=2));print(json.dumps(r))
