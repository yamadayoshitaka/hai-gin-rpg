#!/usr/bin/env python3
"""Fit the shared V4 morph controls to measured frontal facial landmark ratios.

Requires an explicitly verified correspondence from MediaPipe IDs to MakeHuman
base vertex indices. Never fabricates correspondences or reference measurements.
No bespoke vertex editing, no identity claim, no automatic QA approval.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from model_data import obj, load_controls, preset, read_delta
from extract_face_landmarks import ratios

FEATURES=("nose_width_ratio","nose_length_ratio","mouth_width_ratio",
          "upper_lip_ratio","lower_lip_ratio","eye_spacing_ratio",
          "eye_height_ratio","chin_length_ratio")
REQUIRED=(234,454,98,327,168,2,61,291,0,13,14,17,133,362,159,145,386,374,152)
FACE_GROUPS={"nose","mouth","eyes","ears","head","forehead","eyebrows","chin","cheek"}

def landmarks(vertices,correspondence):
    # MakeHuman source coordinates: x horizontal, y vertical, z depth.
    return {i:(float(vertices[correspondence[i],0]),
               float(vertices[correspondence[i],1])) for i in REQUIRED}

def fit(assets,preset_path,measurements_path,correspondence_path,out,
        max_iterations=8,regularization=.015):
    data=Path(assets)/"makehuman/data"
    raw,_,_=obj(data/"3dobjs/base.obj")
    controls=load_controls(data,len(raw))
    cfg=json.loads(Path(preset_path).read_text())
    target=json.loads(Path(measurements_path).read_text())
    target=target.get("measurements",target)
    if not all(k in target and np.isfinite(target[k]) and 0<float(target[k])<2 for k in FEATURES):
        raise ValueError("Real reference facial ratios required for all supported features")
    ids=json.loads(Path(correspondence_path).read_text())
    if ids.get("verified") is not True or ids.get("topology")!="makehuman/data/3dobjs/base.obj":
        raise ValueError("Explicitly verified MakeHuman vertex correspondence required")
    mp={int(k):int(v) for k,v in ids["mediapipe_to_vertex"].items()}
    if not all(k in mp and 0<=mp[k]<len(raw) for k in REQUIRED):
        raise ValueError("Incomplete or out-of-bounds vertex correspondence")
    if len({mp[k] for k in REQUIRED})!=len(REQUIRED):
        raise ValueError("Duplicate correspondence vertices")
    base,_=preset(data,raw,cfg,controls)
    selected=np.array([mp[k] for k in REQUIRED],dtype=int)
    names=[];columns=[];limits=[]
    for name,c in sorted(controls.items()):
        if c["group"] not in FACE_GROUPS:continue
        neg=read_delta(data/"targets"/c["negative"],len(raw))[selected,:2] if c["negative"] else None
        pos=read_delta(data/"targets"/c["positive"],len(raw))[selected,:2] if c["positive"] else None
        if not ((pos is not None and np.any(np.abs(pos)>1e-8)) or (neg is not None and np.any(np.abs(neg)>1e-8))):
            continue
        names.append(name);columns.append((neg,pos));limits.append(c["limits"])
    if not names:raise ValueError("No facial controls affect verified landmarks")
    original=np.array([float(cfg.get("shape",{}).get(n,0)) for n in names])
    x=original.copy()
    base_points=base[selected,:2].copy()
    desired=np.array([float(target[k]) for k in FEATURES])
    def evaluate(z):
        v=base_points.copy()
        for i,(neg,pos) in enumerate(columns):
            # Preserve the actual piecewise sign behavior of MakeHuman morphs.
            before=original[i];after=z[i]
            def contribution(value):
                if value>0:return value*pos
                if value<0:
                    if neg is None:raise ValueError("Negative value for positive-only morph")
                    return -value*neg
                return 0
            v+=contribution(after)-contribution(before)
        pts={k:(float(v[j,0]),float(v[j,1])) for j,k in enumerate(REQUIRED)}
        measured=ratios(pts)
        return np.array([measured[k] for k in FEATURES])
    lo=np.array([v[0] for v in limits]);hi=np.array([v[1] for v in limits])
    history=[]
    for iteration in range(max_iterations):
        y=evaluate(x);error=y-desired
        history.append({"iteration":iteration,"ratio_rmse":float(np.sqrt(np.mean(error**2)))})
        J=np.zeros((len(FEATURES),len(x)))
        for j in range(len(x)):
            step=.005
            candidate=x.copy();candidate[j]=min(hi[j],x[j]+step)
            if candidate[j]==x[j]:candidate[j]=max(lo[j],x[j]-step)
            if candidate[j]!=x[j]:J[:,j]=(evaluate(candidate)-y)/(candidate[j]-x[j])
        # Damped minimum-norm step in feature space, keeping the shared controls bounded.
        system=J@J.T+regularization*np.eye(len(FEATURES))
        dx=-J.T@np.linalg.solve(system,error)
        accepted=False
        for scale in (1,.5,.25,.125,.0625):
            candidate=np.clip(x+scale*dx,lo,hi)
            if np.linalg.norm(evaluate(candidate)-desired)<np.linalg.norm(error)-1e-9:
                x=candidate;accepted=True;break
        if not accepted:break
    updated=json.loads(json.dumps(cfg))
    for i,(name,value) in enumerate(zip(names,x)):
        if abs(value-original[i])>1e-5:
            updated.setdefault("shape",{})[name]=round(float(value),6)
    updated["reference_status"]="geometry_landmark_fit_unapproved"
    report={"approved":False,"publicationAllowed":False,"method":"bounded_morph_landmark_least_squares",
            "reference_measured":True,"verified_correspondence":True,
            "controls_considered":len(names),"controls_changed":sum(abs(x-original)>1e-5),
            "initial_ratios":dict(zip(FEATURES,map(float,evaluate(original)))),
            "target_ratios":dict(zip(FEATURES,map(float,desired))),
            "fitted_ratios":dict(zip(FEATURES,map(float,evaluate(x)))),
            "iterations":history,
            "limitations":["2D frontal projection, not 3D identity","Correspondence must be manually verified",
                           "Render and texture QA still required"]}
    dest=Path(out);dest.mkdir(parents=True,exist_ok=True)
    (dest/"fitted_preset.json").write_text(json.dumps(updated,indent=2)+"\n")
    (dest/"fit_report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("assets","preset","measurements","correspondence","out"):
        p.add_argument("--"+key,required=True)
    a=p.parse_args()
    print(json.dumps(fit(a.assets,a.preset,a.measurements,a.correspondence,a.out),indent=2))
