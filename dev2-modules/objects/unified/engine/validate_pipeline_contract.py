#!/usr/bin/env python3
"""Fail-closed DEV2 pipeline contract preflight. No approval or placement writes."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def audit(registry_path, workflow_path):
    errors=[]
    registry=json.loads(Path(registry_path).read_text(encoding="utf-8"))
    rows=registry.get("items", [])
    ids=[row.get("id") for row in rows]
    if len(ids)!=len(set(ids)): errors.append("duplicate object IDs")
    approved=0
    exhausted=0
    for row in rows:
        oid=row.get("id", "<missing>")
        if not oid or oid=="<missing>": errors.append("missing object ID")
        cycle=row.get("photorealRevisionCycle",0)
        limit=row.get("photorealRevisionLimit",5)
        if not isinstance(cycle,int) or not isinstance(limit,int) or cycle<0 or limit!=5 or cycle>limit:
            errors.append(f"{oid}: invalid five-cycle history")
        if cycle==5 and row.get("visualReview")=="rejected":
            exhausted+=1
            if row.get("approved") or row.get("status")=="approved":
                errors.append(f"{oid}: exhausted rejected candidate approved")
        if row.get("status")=="candidate" and row.get("approved"):
            errors.append(f"{oid}: candidate marked approved")
        if row.get("approved") or row.get("status")=="approved":
            approved+=1
            quality=row.get("qualityReview",{})
            for field in ("geometry","pbrMaterials","seams","mobilePerformance"):
                if quality.get(field) is not True:
                    errors.append(f"{oid}: approval lacks {field} evidence")
            if not quality.get("evidence"):
                errors.append(f"{oid}: approval lacks review evidence")
        if row.get("status")=="candidate":
            if row.get("assetType")=="pbr_surface":
                # A texture-only surface is not an individual GLB candidate.
                # Preserve its fail-closed quality gate and validate all channels.
                maps=row.get("pbrMaps",{})
                if set(maps)!={"baseColor","normal","roughness"}:
                    errors.append(f"{oid}: missing PBR channel mapping")
                else:
                    for channel,ref in maps.items():
                        if not isinstance(ref,str) or not ref.startswith("map-tiles/terrain-pbr/") or ".." in ref:
                            errors.append(f"{oid}: unsafe PBR {channel} path")
                        elif not (ROOT/ref).is_file():
                            errors.append(f"{oid}: missing PBR {channel} file")
                if row.get("approved") or row.get("photorealApproved"):
                    errors.append(f"{oid}: provisional surface improperly approved")
            elif not row.get("candidateModel"):
                errors.append(f"{oid}: candidate missing individual GLB")
    workflow=Path(workflow_path).read_text(encoding="utf-8")
    for required in ("fail-fast: false","QUALITY_HOLD_EXHAUSTED","QUALITY_HOLD_PENDING_VISUAL_REVIEW","UNAPPROVED_INDEPENDENT_VISUAL_EVIDENCE_READY"):
        if required not in workflow: errors.append(f"parallel workflow lacks guard: {required}")
    return {"items":len(rows),"approved":approved,"exhausted_rejected":exhausted,"errors":errors}

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--registry",type=Path,default=ROOT/"registry.json")
    ap.add_argument("--workflow",type=Path,default=ROOT.parents[1]/".github/workflows/dev2-parallel-nature-generation.yml")
    args=ap.parse_args()
    result=audit(args.registry,args.workflow)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["errors"]: raise SystemExit(1)
