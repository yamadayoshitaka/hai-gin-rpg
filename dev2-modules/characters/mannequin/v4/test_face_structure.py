"""Geometry regression checks using the exact pinned human topology."""
import argparse,json
from pathlib import Path
import numpy as np
from model_data import obj,subset,preset,get_cfg,load_controls,to_world
from face_structure import deform,metrics,RIM_IDS,SCHEMA,transfer_attachment_delta

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--assets',type=Path,required=True);ap.add_argument('--preset',type=Path,required=True);ap.add_argument('--out',type=Path);a=ap.parse_args()
    data=a.assets/'makehuman/data';raw,uv,g=obj(data/'3dobjs/base.obj');ids,faces,_=subset(g,['body'])
    cfg=get_cfg(a.preset);source,height=preset(data,raw,cfg,load_controls(data,len(raw)))
    world=to_world(source,source[ids,1].min(),height/np.ptp(source[ids,1]))
    assert np.array_equal(world,deform(world,ids,{})), 'neutral cage changed'
    # Helper geometry must remain byte-for-byte stationary even for extreme
    # facial controls; attachments are driven separately via fixed anchors.
    helper=np.ones(len(world),dtype=bool);helper[ids]=False
    extremes={region:{key:hi for key,(lo,hi,default) in schema.items()} for region,schema in SCHEMA.items()}
    all_max=deform(world,ids,extremes)
    assert np.array_equal(world[helper],all_max[helper]), 'face cage moved non-skin vertices'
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
    # Exercise every new eye control at both extrema on pinned topology.
    for side,other_side in (("L","R"),("R","L")):
        other=RIM_IDS[other_side]["upper"]+RIM_IDS[other_side]["lower"]
        for key in ("inner_tip","outer_tip","upper_curve","lower_curve"):
            lo,hi,_=SCHEMA["eye_"+side][key]
            for value in (lo,hi):
                q=deform(world,ids,{"eye_"+side:{key:value}})
                assert np.max(np.abs(q[other]-world[other]))<1e-12, (side,key,value)
                assert np.array_equal(q[non_head],world[non_head])
                assert np.max(np.abs(q-world))>1e-9, ("inactive control",side,key)
    # Fixed binding interpolation test: unrelated skin vertex must not move attachment.
    n=np.zeros((3,3));d=n.copy();d[0,2]=.002;d[1,2]=.004;d[2,0]=100.
    a0=np.array([[1.,2.,3.]])
    assert np.allclose(transfer_attachment_delta(n,d,a0,[[0,1]],[[.25,.75]]),[[1.,2.,3.0035]])
    # Local mouth/nose controls must be effective without moving eyelid rims
    # or unrelated auxiliary source geometry.
    all_rims=np.asarray([i for side in RIM_IDS.values() for ring in side.values() for i in ring],dtype=int)
    for region in ('mouth','nose'):
        for key,(lo,hi,default) in SCHEMA[region].items():
            for value in (lo,hi):
                q=deform(world,ids,{region:{key:value}})
                assert np.max(np.abs(q[all_rims]-world[all_rims]))<1e-12, (region,key,'eye leakage')
                assert np.array_equal(q[helper],world[helper]), (region,key,'helper leakage')
                assert np.max(np.abs(q-world))>1e-9, (region,key,'inactive control')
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
