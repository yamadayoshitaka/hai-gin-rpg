#!/usr/bin/env python3
"""Reference-to-V4 candidate orchestration. Never approves, publishes or overwrites.
Input is registered reference_manifest.json; image fitting requires actual image and V4 schema.
"""
import argparse,json,subprocess,sys,hashlib
from pathlib import Path
from fit_landmarks import fit
from extract_face_landmarks import detect,ratios

def prepare(manifest_path,schema_path,out,landmarks=None):
    manifest=json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("baseline_id")!="dev2-anatomical-mannequin-v4-baseline" or not manifest.get("rights_confirmed"):
        raise ValueError("Unregistered baseline or rights missing")
    if manifest.get("quality",{}).get("approved") or manifest.get("publicationAllowed"):
        raise ValueError("Approved/published manifest cannot be reused as candidate")
    img=Path(manifest["source_image"]["path"])
    if not img.is_file() or hashlib.sha256(img.read_bytes()).hexdigest()!=manifest["source_image"]["sha256"]:
        raise ValueError("Original image missing or modified")
    schema=json.loads(Path(schema_path).read_text(encoding="utf-8"))
    if not schema or not isinstance(schema,dict):raise ValueError("Missing real V4 parameter schema")
    if landmarks:
        payload=json.loads(Path(landmarks).read_text(encoding="utf-8"))
        measures=payload.get("measurements",payload)
    else:
        measures=ratios(detect(img))
    measures={k:v for k,v in measures.items() if v is not None}
    shape,report=fit(measures,schema)
    if not shape:raise ValueError("No mapped real V4 morphs; check schema and landmark mapping")
    preset={"feminine":.95,"height_m":1.68,"body_build":-.16,"muscle":.05,"shape":shape,
            "hair":{"enabled":False}}
    # Hair deliberately disabled until explicit reference-based parameters supplied.
    out=Path(out)
    if out.exists():raise FileExistsError("Candidate output exists; no overwrite")
    out.mkdir(parents=True)
    (out/"v4_candidate_preset.json").write_text(json.dumps(preset,indent=2)+"\n")
    audit={"character_id":manifest["character_id"],"baseline_id":manifest["baseline_id"],
           "image_sha256":manifest["source_image"]["sha256"],"status":"initial_geometry_fit_only",
           "mapped_morphs":len(shape),"report":report,"approved":False,
           "placementAllowed":False,"publicationAllowed":False,
           "missing":["Reference-derived hair","Authorized PBR projection","Render QA","Body fitting","Pixel 8a QA"]}
    (out/"fit_audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    return audit

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",required=True);p.add_argument("--schema",required=True)
    p.add_argument("--out",required=True);p.add_argument("--landmarks")
    a=p.parse_args()
    print(json.dumps(prepare(a.manifest,a.schema,a.out,a.landmarks),indent=2))
if __name__=="__main__":main()
