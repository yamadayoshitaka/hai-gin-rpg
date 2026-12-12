"""Fail closed: preview execution is not production approval."""
import json
from pathlib import Path
REQUIRED=("source_gate","calibration_gate","silhouette_gate","local_shape_gate","intersection_gate","texture_gate","motion_gate","optimization_gate","viewer_gate")
def verify(reports):
    ids=[r.get("character") for r in reports]
    unique=len(ids)==4 and len(set(ids))==4 and all(ids)
    results=[]
    for r in reports:
        missing=[k for k in REQUIRED if r.get(k) is not True]
        motion=r.get("motion_validation",{})
        required_motion={"joy","anger","sadness","fun","surprise","a","i","u","e","o","blink","closed","gaze","speech_sync","hair_sway","animated_collision","gltf_roundtrip"}
        required_motion.update(r.get("registered_expressions",[]))
        for name in sorted(required_motion):
            evidence=motion.get(name,{})
            if not isinstance(evidence,dict) or evidence.get("passed") is not True or not evidence.get("evidence"):
                missing.append("motion:"+name)
        scores=r.get("reference_scores",{})
        for group in ("bald","hair","assy","face_parts"):
            refs=scores.get(group,{})
            expected=set(r.get("expected_references",{}).get(group,[]))
            if not expected or set(refs)!=expected or any(not isinstance(v,(int,float)) or not .95<=v<=1 for v in refs.values()):
                missing.append(group+"_reference_gate")
        results.append({"character":r.get("character"),"failed":missing,"approved":not missing})
    return {"releaseApproved":bool(unique and all(r["approved"] for r in results)),"four_distinct_characters":bool(unique),"results":results}
if __name__=="__main__":
    import sys
    reports=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
    result=verify(reports)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result["releaseApproved"] else 1)
