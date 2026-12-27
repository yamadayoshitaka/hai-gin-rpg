"""Geometry regression checks using the exact pinned human topology."""
import argparse,json
from pathlib import Path
import numpy as np
from model_data import obj,subset,preset,get_cfg,load_controls,to_world
from face_structure import deform,metrics,RIM_IDS

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--assets',type=Path,required=True);ap.add_argument('--preset',type=Path,required=True);ap.add_argument('--out',type=Path);a=ap.parse_args()
    data=a.assets/'makehuman/data';raw,uv,g=obj(data/'3dobjs/base.obj');ids,faces,_=subset(g,['body'])
    cfg=get_cfg(a.preset);source,height=preset(data,raw,cfg,load_controls(data,len(raw)))
    world=to_world(source,source[ids,1].min(),height/np.ptp(source[ids,1]))
    assert np.array_equal(world,deform(world,ids,{})), 'neutral cage changed'
    final=deform(world,ids,cfg['face_structure'])
    base_metrics,new_metrics=metrics(world),metrics(final)
    for side in ('L','R'):
        assert new_metrics[side]['aspect']<base_metrics[side]['aspect']
        assert new_metrics[side]['rim_width_m']>base_metrics[side]['rim_width_m']
        assert abs(new_metrics['L']['aspect']-new_metrics['R']['aspect'])<.005
    # Bidirectional independent control: a one-sided eyelid change must not
    # move the opposite lid. Out-of-bounds control must fail.
    changed=deform(world,ids,{'eye_L':{'upper_open':.7}})
    other=RIM_IDS['R']['upper']+RIM_IDS['R']['lower']
    assert np.max(np.abs(changed[other]-world[other]))<1e-12
    try:deform(world,ids,{'eye_L':{'upper_open':-1}})
    except ValueError:pass
    else:raise AssertionError('out-of-range value accepted')
    non_head=world[:,2]<height*.8
    assert np.array_equal(world[non_head],final[non_head]),'face deform altered body'
    # Compare triangle normals on same original cage, using identical topology.
    tris=np.asarray([t for face in faces for t in [(face[0],face[i],face[i+1]) for i in range(1,len(face)-1)]])
    def cross(positions):
        v=positions[ids][tris];return np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    old,new=cross(world),cross(final)
    mag0,mag1=np.linalg.norm(old,axis=1),np.linalg.norm(new,axis=1)
    active=(mag0>1e-11)
    reversed_count=int(np.count_nonzero((old*new).sum(1)[active]<0))
    min_area_ratio=float(np.min(mag1[active]/mag0[active]))
    assert reversed_count==0, f'{reversed_count} triangle normal reversals'
    assert min_area_ratio>.15,'local near-collapse'
    result={'neutral_identity':True,'one_sided_independence':True,'body_unchanged':True,'reversed_triangles':reversed_count,'minimum_area_ratio':min_area_ratio,'before':base_metrics,'after':new_metrics,'approved':False}
    print(json.dumps(result,indent=2))
    if a.out:a.out.write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
