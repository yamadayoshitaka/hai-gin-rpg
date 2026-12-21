"""Build a generic design candidate; unresolved geometry blocks generation."""
import argparse
import json
import math
import re
from pathlib import Path

def build(root, object_id, material_id):
    root = Path(root)
    if not re.fullmatch(r"[A-Za-z0-9_-]+",object_id):
        raise ValueError("Invalid object ID")
    measurements = json.loads((root/"measurements.json").read_text())
    dimensions = [measurements.get(k) for k in ("widthM","depthM","heightM")]
    issues = []
    if not all(isinstance(v,(int,float)) and math.isfinite(v) and v>0 for v in dimensions):
        issues.append("absolute_dimensions_unresolved")
    if not material_id:
        issues.append("material_unresolved")
    # Silhouette components are observations, not verified 3D parts.
    issues.append("semantic_parts_and_3d_geometry_unresolved")
    candidate = {"schemaVersion":1,"id":object_id,"material":{"id":material_id},"dimensionsM":dimensions,"parts":[],"observations":measurements["views"],"status":"analysis_candidate","generationReady":False,"blockingIssues":issues}
    (root/"design-candidate.json").write_text(json.dumps(candidate,indent=2),encoding="utf-8")
    return candidate

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--object-id",required=True)
    p.add_argument("--material-id")
    a = p.parse_args()
    print(json.dumps(build(a.root,a.object_id,a.material_id)))
