#!/usr/bin/env python3
"""Conservative frontal landmark gate. A score is an engineering metric, not identity probability."""
import argparse,json,math
from pathlib import Path
from landmarks_v4 import GROUPS,compare,detect,LandmarkFailure

REQUIRED=("eyes","nose","mouth","contour")
def evaluate(reference,render,threshold=.95):
    if not 0<threshold<=1: raise ValueError("Invalid threshold")
    result=compare(detect(reference),detect(render))
    # Normalized landmark distances; a 5% interocular-distance budget for each region.
    region_scores={k:max(0.,1.-result["groups"][k]) for k in REQUIRED}
    score=min(region_scores.values())
    return {"approved":bool(score>=threshold),"score":float(score),
            "target":threshold,"region_scores":region_scores,
            "landmark_mean":result["landmark_mean"],
            "method":"minimum regional normalized landmark agreement",
            "warning":"Not an identity probability or a guarantee of anatomical fidelity"}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("reference");p.add_argument("render");p.add_argument("--threshold",type=float,default=.95)
    p.add_argument("--output",default="front-fit-report.json")
    a=p.parse_args()
    try:
        result=evaluate(a.reference,a.render,a.threshold)
        Path(a.output).write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(json.dumps(result,indent=2))
        return 0 if result["approved"] else 3
    except (LandmarkFailure,ValueError,OSError) as exc:
        print("FAIL CLOSED:",exc)
        return 2
if __name__=="__main__":
    raise SystemExit(main())
