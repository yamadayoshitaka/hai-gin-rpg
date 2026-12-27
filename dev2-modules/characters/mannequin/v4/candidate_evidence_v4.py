"""Summarize real GLB candidate evidence; never auto-approve.

Usage: python3 candidate_evidence_v4.py --directory iteration_001
"""
import argparse,json,hashlib,math
from pathlib import Path

REQUIRED=("mannequin_v4_lod0.glb","face_front_glb.png",
          "face_front_no_hair.png","roundtrip.json",
          "skin_glb_audit.json","landmark_metrics.json",
          "cheek_diagnostics.json","hair_diagnostics.json",
          "hair_difference_mask.png")
def collect(directory):
    d=Path(directory)
    missing=[name for name in REQUIRED if not (d/name).is_file() or (d/name).stat().st_size==0]
    result={"approved":False,"publication_allowed":False,
            "files_present":len(REQUIRED)-len(missing),"files_required":len(REQUIRED),
            "missing":missing,"manual_review_required":True,
            "limitations":["Reference image match is not proof of 3D anatomical realism",
                           "Hair/cheek appearance requires visual inspection",
                           "LOD and Pixel 8a runtime performance are not assessed"]}
    if missing:return result
    glb=d/REQUIRED[0]
    result["glb_sha256"]=hashlib.sha256(glb.read_bytes()).hexdigest()
    for name in ("roundtrip.json","skin_glb_audit.json","landmark_metrics.json",
                 "cheek_diagnostics.json","hair_diagnostics.json"):
        try:result[name.removesuffix(".json")]=json.loads((d/name).read_text())
        except (ValueError,UnicodeError) as exc:
            result["missing"].append("invalid JSON: "+name)
    if result.get("roundtrip",{}).get("passed") is not True:
        result["missing"].append("GLB roundtrip explicitly failed")
    if result.get("skin_glb_audit",{}).get("issues"):
        result["missing"].append("Skin GLB audit reported issues")
    landmark=result.get("landmark_metrics",{}).get("landmark_mean")
    if (isinstance(landmark,bool) or not isinstance(landmark,(int,float))
            or not math.isfinite(landmark) or landmark<0):
        result["missing"].append("Invalid landmark error metric")
    result["evidence_complete"]=not result["missing"]
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--directory",required=True)
    a=p.parse_args();d=Path(a.directory)
    result=collect(d)
    (d/"candidate_evidence.json").write_text(json.dumps(result,indent=2))
    if result["missing"]:raise SystemExit("Incomplete candidate evidence: "+str(result["missing"]))
    print("Evidence manifest complete; candidate NOT approved")

if __name__=="__main__":main()
