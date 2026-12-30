"""No-portrait V13 hair formative audit, CLI inputs use protected arbitrary GLBs.

Run:
  PYTHONPATH=. python test_portrait_hair_v13.py --source v10.glb --source v12.glb --output NEW_DIR [--bvh]
This is geometry/attachment/area testing; only with --bvh are representative
combined candidates independently checked for new head/strand intersections.
Failed combinations are explicitly retained as physical range rejections.
"""
import argparse,json
from pathlib import Path
import numpy as np
from portrait_hair_v13 import REGISTRY, fields, ROOT_RINGS, anatomy
from portrait_profile_v12 import Geometry, guard, sha
from portrait_fit_v12 import collision_audit

PROFILES={
 'inward_local':{**{f'R.edge_x_{i:02d}_m':.012 for i in range(2,8)},**{f'L.edge_x_{i:02d}_m':-.006 for i in range(2,8)}},
 'outward_local':{**{f'R.edge_x_{i:02d}_m':-.008 for i in range(2,8)},**{f'L.edge_x_{i:02d}_m':.008 for i in range(2,8)}},
 'right_inward_bias':{'R.bias_x_m':.012},
 'left_inward_bias':{'L.bias_x_m':-.007},
 'all_inward_small':{**{f'R.edge_x_{i:02d}_m':.006 for i in range(2,8)},**{f'L.edge_x_{i:02d}_m':-.004 for i in range(2,8)}}}

def one(path,out,key,bvh):
    first=sha(path);geo=Geometry(path);old=geo.old;t=geo.t
    assert not fields(old,t,{k:0. for k in REGISTRY}),'Neutral no longer identity'
    rr={'source':str(path),'source_sha256':first,'reference_images_used':False,
        'regression_rounds_used':0,'anatomy_eye_scalp_ipd_m':anatomy(old),'axes':{},'combined':{}}
    for k,s in REGISTRY.items():
        trials=[]
        for factor in (-1.,-.5,.5,1.):
            v=(s['maximum'] if factor>0 else -s['minimum'])*factor
            try:
                ds=fields(old,t,{k:v});g=guard(old,t,ds)
                assert ds and all(np.max(abs(x.reshape(-1,27,7,3)[:,:ROOT_RINGS]))<1e-10 for x in ds.values())
                trials.append({'value':v,'ok':True,'geometry':g})
            except (ValueError,AssertionError) as ex:
                trials.append({'value':v,'ok':False,'reason':str(ex)})
        rr['axes'][k]=trials
    for name,p in PROFILES.items():
        try:
            ds=fields(old,t,p);g=guard(old,t,ds)
            v={**old,**{n:old[n]+d for n,d in ds.items()}}
            ok,h=collision_audit(geo,v,out,key+'_'+name) if bvh else (None,{'status':'not_run'})
            rr['combined'][name]={'profile':p,'geometry':g,'collision_audit':h,'pass':ok}
        except (ValueError,AssertionError) as ex:
            rr['combined'][name]={'profile':p,'pass':False,'reason':str(ex)}
    assert sha(path)==first,'Source changed'
    return rr

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',action='append',required=True);ap.add_argument('--output',required=True);ap.add_argument('--bvh',action='store_true')
    a=ap.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    report={str(i):one(src,out,str(i),a.bvh) for i,src in enumerate(a.source)}
    (out/'report.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main()
