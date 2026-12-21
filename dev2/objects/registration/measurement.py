"""Candidate measurement adapter. Absolute scale must be explicitly supplied."""
import argparse, json, sys, math
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools/universal-model-studio-v1"))
from measure import combine
from part_measure import fuse_part

def run(analysis, specification):
    if analysis.get("status") != "candidate" or not analysis.get("measurement_ready"):
        raise ValueError("validated orthographic candidate views required")
    views = analysis["views"]
    if any(v["projection"] != "orthographic" for v in views.values()):
        raise ValueError("orthographic views required")
    scale = specification.get("referenceHeight")
    height = None
    if scale is not None:
        height = scale["valueM"]
        if scale["provenance"] not in ("observed","estimated","specified") or not scale.get("source"):
            raise ValueError("scale provenance and source required")
        if not math.isfinite(height) or height <= 0:
            raise ValueError("invalid reference height")
    result = combine(analysis,height)
    result.update(objectId=analysis["objectId"],referenceHeight=scale,
                  parts=[],sourceViews={k:{"sourceSha256":v["sourceSha256"],
                  "sourceRegionPx":v["sourceRegionPx"],"bbox_px":v["bbox_px"]}
                  for k,v in views.items()})
    frames = {k:v["bbox_px"] for k,v in views.items()}
    seen=set()
    for part in specification.get("parts",[]):
        pid=part["id"]
        if pid in seen:
            raise ValueError("duplicate part id")
        seen.add(pid)
        if part["provenance"] not in ("observed","estimated","specified") or not part.get("source"):
            raise ValueError("part provenance and source required")
        if height is None:
            result["warnings"].append("Metric part measurement blocked: "+pid)
            continue
        row=fuse_part(pid,part["boxes"],frames,height)
        row.update(provenance=part["provenance"],source=part["source"])
        result["parts"].append(row)
    result["structure_ready"] = height is not None and bool(result["parts"]) and all(
        all(v is not None for v in p["dimensions"].values()) and
        all(v is not None for v in p["center"].values()) for p in result["parts"])
    if not result["structure_ready"]:
        result["warnings"].append("Missing scale or complete semantic part observations")
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("analysis",type=Path)
    p.add_argument("specification",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    out=a.output.resolve()
    if (REPO/"work/registration").resolve() not in out.parents:
        raise ValueError("candidate work directory required")
    r=run(json.loads(a.analysis.read_text()),json.loads(a.specification.read_text()))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8") as f:
        json.dump(r,f,indent=2,allow_nan=False)
    if not r["structure_ready"]:
        sys.exit(2)
