#!/usr/bin/env python3
"""Bounded image-measurement regression for V4 candidate presets.

Supply measured 2D landmark ratios from REAL reference and candidate renders.
At least two distinct candidate observations are required. Never infer missing
observations, invent 95% similarity, or auto-approve a model.
"""
import argparse,json
from pathlib import Path
import numpy as np

FEATURES=("nose_width_ratio","nose_length_ratio","mouth_width_ratio",
          "upper_lip_ratio","lower_lip_ratio","eye_spacing_ratio",
          "eye_height_ratio","chin_length_ratio")
def read(path):
    return json.loads(Path(path).read_text())
def measurements(path):
    obj=read(path);v=obj.get("measurements",obj)
    if not all(k in v and isinstance(v[k],(int,float)) and np.isfinite(v[k]) for k in FEATURES):
        raise ValueError("Measured real-image features missing: "+str(path))
    return np.array([v[k] for k in FEATURES],dtype=float)
def run(args):
    if len(args.observation)<2:raise ValueError("At least two actual rendered observations required")
    base=read(args.base);reference=measurements(args.reference)
    samples=[]
    for path in args.observation:
        obs=read(path)
        if obs.get("actual_render") is not True:raise ValueError("Actual render confirmation required: "+path)
        p=read(obs["preset"]);y=measurements(obs["measurements"])
        samples.append((p,y,path))
    if not any(read(args.base).get("shape",{}) != p.get("shape",{}) for p,_,_ in samples):
        raise ValueError("No changed morph parameters in observed samples")
    names=sorted(set().union(*(p.get("shape",{}).keys() for p,_,_ in samples),base.get("shape",{}).keys()))
    x0=np.array([base.get("shape",{}).get(n,0.) for n in names],dtype=float)
    X=np.array([[p.get("shape",{}).get(n,0.) for n in names] for p,_,_ in samples])
    Y=np.array([y for _,y,_ in samples])
    changed=np.where(np.ptp(X,axis=0)>1e-7)[0]
    if len(changed)==0:raise ValueError("Observed presets have no parameter variation")
    # Ridge regression on measured finite differences; underdetermined axes
    # remain unchanged. Damping and trust region prevent unverified jumps.
    D=X[:,changed]-X[0,changed]
    F=Y-Y[0]
    if np.linalg.norm(D)<1e-8:raise ValueError("No usable measured morph perturbation")
    jac=np.linalg.solve(D.T@D+args.ridge*np.eye(len(changed)),D.T@F)
    predicted=Y[0]+(x0[changed]-X[0,changed])@jac
    if not np.all(np.isfinite(predicted)):raise ValueError("Nonfinite regression prediction")
    residual=reference-predicted
    step=jac@np.linalg.solve(jac.T@jac+args.ridge*np.eye(len(FEATURES)),residual)
    delta=np.clip(step,-args.max_step,args.max_step)
    next_x=x0.copy()
    next_x[changed]=np.clip(x0[changed]+delta,-1.,1.)
    candidate=json.loads(json.dumps(base))
    candidate.setdefault("shape",{})
    for idx in changed:candidate["shape"][names[idx]]=round(float(next_x[idx]),6)
    candidate["reference_status"]="measured_image_regression_trial_unapproved"
    candidate["approved"]=False;candidate["publicationAllowed"]=False
    candidate["regression_parent"]=str(args.base)
    candidate["regression_observations"]=[path for _,_,path in samples]
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/"next_preset.json").write_text(json.dumps(candidate,indent=2)+"\n")
    report={"approved":False,"publicationAllowed":False,"method":"bounded_real_render_ratio_regression",
            "actual_observations":[path for _,_,path in samples],
            "features":list(FEATURES),"target":reference.tolist(),
            "baseline_predicted":predicted.tolist(),
            "baseline_ratio_rmse":float(np.sqrt(np.mean(residual**2))),
            "changed_controls":[names[i] for i in changed if abs(next_x[i]-x0[i])>1e-7],
            "step_limit":args.max_step,
            "note":"No 95% score asserted; render new preset and remeasure before judging improvement"}
    (out/"regression_report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base",required=True);p.add_argument("--reference",required=True)
    p.add_argument("--observation",action="append",required=True,
                   help="JSON with actual_render:true, preset:path, measurements:path")
    p.add_argument("--out",required=True)
    p.add_argument("--max-step",type=float,default=.08)
    p.add_argument("--ridge",type=float,default=.01)
    a=p.parse_args()
    if not 0<a.max_step<=.25 or a.ridge<=0:p.error("Unsafe regression bounds")
    print(json.dumps(run(a),indent=2))
