"""Independent Blender BVH relative hair/body and local mesh contact check.
Counts strand distal contacts; follicle-root attachment intentionally excluded.
Do not turn these comparisons into a full anatomical collision certificate.
"""
import sys,argparse,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
p=argparse.ArgumentParser();p.add_argument('fixture');p.add_argument('output');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
f=np.load(a.fixture);base=f['ContinuousBody__old'];new=f['ContinuousBody__new'];t=f['ContinuousBody__tri']
tree0=BVHTree.FromPolygons(base.tolist(),t.tolist(),all_triangles=True,epsilon=0)
tree1=BVHTree.FromPolygons(new.tolist(),t.tolist(),all_triangles=True,epsilon=0)
out={}
for k in f.files:
    if not k.startswith('Hair_R9_') or not k.endswith('__old'):continue
    n=k[:-5];v=f[k];w=f[n+'__new'];tr=f[n+'__tri']
    # exclude triangles joined to first 3 rings (=root section)
    use=np.min((tr%189)//7,axis=1)>=3;tt=tr[use]
    def inspect(tree,q):
        h=BVHTree.FromPolygons(q.tolist(),tt.tolist(),all_triangles=True,epsilon=0)
        hits=tree.overlap(h)
        return set((int(i),int(j)) for i,j in hits),set(int(tt[j,0]//189) for i,j in hits)
    p0,s0=inspect(tree0,v);p1,s1=inspect(tree1,w)
    out[n]={'old_pairs':len(p0),'new_pairs':len(p1),'additional_pairs':len(p1-p0),'old_contact_strands':len(s0),'new_contact_strands':len(s1),'additional_contact_strands':len(s1-s0),'new_strand_ids':sorted(s1-s0)}
r={'source_sha':str(f['source_sha']),'candidate_sha':str(f['candidate_sha']),'scope':'actual head/upper neck triangles versus hair beyond the first three rings; preexisting contact separately counted; not hair-hair collision','checks':out,'approved':False}
Path(a.output).write_text(json.dumps(r,indent=2));print(json.dumps(r))
