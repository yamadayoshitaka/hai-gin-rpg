"""Candidate-only frontal eye fit from matched source-image landmark reports.

The baseline source must be the reference for the supplied master. Ratios are
relative to iris spacing, not physical dimensions or independent 3D landmarks.
"""
import argparse, json, math, hashlib
from pathlib import Path
from statistics import mean
from head_fit import fit

METHOD="mediapipe_face_landmarker_v1_native_pixels"

def checked(report):
    if report.get("method") != METHOD or report.get("view") != "front" or not report.get("fit_ready") or report.get("landmark_count") != 478:
        raise ValueError("eligible frontal landmark report required")
    points=report["landmarks_native_px"]
    if len(points)!=478 or not all(len(p)==2 and all(math.isfinite(v) for v in p) for p in points):
        raise ValueError("invalid landmark coordinates")
    def dist(a,b,axis):
        v=abs(points[a][axis]-points[b][axis])
        if not math.isfinite(v) or v<=0: raise ValueError("invalid landmark separation")
        return v
    iris=dist(468,473,0)
    return {"eye_width":mean([dist(33,133,0),dist(362,263,0)])/iris,
            "eye_height":mean([dist(159,145,1),dist(386,374,1)])/iris}

def run(master,target_report,reference_report,target,baseline,reference_sha256):
    if reference_sha256!=reference_report.get("sha256"):
        raise ValueError("reference source hash mismatch")
    if target_report.get("model_sha256")!=reference_report.get("model_sha256"):
        raise ValueError("landmark model mismatch")
    a,b=checked(target_report),checked(reference_report)
    # Existing fit consumes model-equivalent dimensions; here use dimensionless
    # ratios via separate candidate-only master controls, never label them meters.
    config,audit=fit(master,target,baseline)
    from head_master_bridge import prepare
    requested={k:master["params"][k]*a[k]/b[k] for k in a}
    config,eye_audit=prepare(config,requested)
    audit["parameters"].update(eye_audit["parameters"])
    audit["missing_parameters"]=[k for k in audit["missing_parameters"] if k not in requested]
    audit["ready"]=all(v["accepted"] for v in audit["parameters"].values())
    audit["fit_complete"]=not audit["missing_parameters"] and audit["ready"]
    audit["source_relative_eye_fit"]={"target":a,"reference":b,"target_sha256":target_report["sha256"],
        "reference_sha256":reference_sha256,"method":"mean bilateral axis-aligned eye aperture divided by horizontal iris spacing",
        "baseline_master_reference_assumed":True,"metric":False,"geometry_accuracy_verified":False}
    return config,audit

def main():
    p=argparse.ArgumentParser()
    p.add_argument("master",type=Path);p.add_argument("target_dir",type=Path)
    p.add_argument("reference_dir",type=Path);p.add_argument("reference_image",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    read=lambda f:json.loads(f.read_text())
    config,audit=run(read(a.master),read(a.target_dir/"landmarks.json"),read(a.reference_dir/"landmarks.json"),
       read(a.target_dir/"target.json"),read(a.target_dir/"baseline.json"),hashlib.sha256(a.reference_image.read_bytes()).hexdigest())
    a.output.mkdir(parents=True,exist_ok=False)
    for name,data in (("assembly",config),("fit_audit",audit)):
        (a.output/(name+".json")).write_text(json.dumps(data,indent=2)+"\n")
    return 0 if audit["ready"] else 2

if __name__=="__main__": raise SystemExit(main())
