#!/usr/bin/env python3
"""Audit actual V4 control displacement on the existing MakeHuman topology.
No fabricated identity score, no mesh replacement, no automatic approval.
"""
import argparse, json
from pathlib import Path
import numpy as np
from model_data import obj,load_controls,read_delta,preset

def audit(assets,preset_path,out):
    data=Path(assets)/"makehuman/data"
    raw,_,groups=obj(data/"3dobjs/base.obj")
    controls=load_controls(data,len(raw))
    cfg=json.loads(Path(preset_path).read_text())
    base,_=preset(data,raw,cfg,controls)
    # Cover the full facial height, including mouth and chin; the previous top 9%\n    # mask excluded many valid facial morphs and mislabeled them as ineffective.\n    # This remains a coarse spatial audit, not a landmark correspondence.\n    y=base[:,1]\n    head=(y>=np.quantile(y,.79)) & (np.abs(base[:,0])<=np.quantile(np.abs(base[:,0]),.73))
    records=[]
    for name,c in sorted(controls.items()):
        if c["group"] not in ("nose","mouth","eyes","ears","head","forehead","eyebrows","chin","cheek"):continue
        variants=[]
        for sign,key in ((-1,"negative"),(1,"positive")):
            path=c.get(key)
            if not path:continue
            delta=read_delta(data/"targets"/path,len(raw))
            mag=np.linalg.norm(delta[head],axis=1)
            variants.append({"sign":sign,"affected_head_vertices":int(np.count_nonzero(mag>1e-7)),
                             "head_max_displacement_source_units":float(mag.max(initial=0)),
                             "head_rms_displacement_source_units":float(np.sqrt(np.mean(mag**2)))})
        records.append({"name":name,"group":c["group"],"limits":c["limits"],"variants":variants,
                        "active_value":cfg.get("shape",{}).get(name,0)})
    unknown=set(cfg.get("shape",{}))-set(controls)
    if unknown:raise ValueError("Unknown V4 morphs: "+str(sorted(unknown)))
    report={"approved":False,"image_match_measured":False,"method":"actual_morph_delta_sensitivity","head_mask":"upper_21_percent_height_center_73_percent_width",\n            "head_mask_vertices":int(head.sum()),
            "controls_total":len(controls),"face_controls_audited":len(records),
            "inactive_face_controls":sum(not x["active_value"] for x in records),
            "controls":records}
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    Path(out).write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="controls"}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--assets",required=True);p.add_argument("--preset",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();audit(a.assets,a.preset,a.out)
