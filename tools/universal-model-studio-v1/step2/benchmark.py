"""Reproducible generated fixtures, not real category recognition benchmarks."""
import argparse,json,tempfile,resource
from pathlib import Path
import numpy as np
from test_reconstruct import fixture,PALETTE
from reconstruct import analyze,deform,join_anchors
def run(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);reports={}
    for kind in ('human','monster','building'):
        sub=root/kind;sub.mkdir(exist_ok=True)
        r=analyze(fixture(kind,sub),sub/'out',96,palette=PALETTE,category=kind)
        reports[kind]={k:r[k] for k in ['initial_iou','final_iou','triangles','elapsed_s','parts']}
    s=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1],[1,1,1]],float);t=s.copy();t[-1,2]+=.1
    warp=float(np.max(np.linalg.norm(deform(s,s,t)-t,axis=1)))
    _,seam=join_anchors(s,[0,1],s[:2]+[.01,0,0])
    return {'scope':'synthetic geometry and explicitly color-coded parts; not real asset accuracy','cases':reports,'warp_control_error_normalized':warp,'anchor_alignment':seam,'peak_rss_kib_linux':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();r=run(a.out);(a.out/'benchmark.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
