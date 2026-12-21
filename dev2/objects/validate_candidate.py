"""Validate candidate GLB and prevent unreviewed assets entering the master."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

def validate(root):
    root=Path(root)
    issues=[]
    asset=root/"visual-hull.glb"
    digest=None
    try:
        data=asset.read_bytes()
        magic,version,length=struct.unpack_from("<4sII",data)
        if magic!=b"glTF" or version!=2 or length!=len(data):
            raise ValueError("Invalid GLB header")
        size,kind=struct.unpack_from("<I4s",data,12)
        if kind!=b"JSON" or 20+size>len(data):
            raise ValueError("Invalid JSON chunk")
        doc=json.loads(data[20:20+size])
        if not doc.get("meshes") or not doc.get("nodes"):
            raise ValueError("Missing geometry")
        digest=hashlib.sha256(data).hexdigest()
    except (OSError,ValueError,struct.error) as exc:
        issues.append(str(exc))
    try:
        comparison=json.loads((root/"comparison.json").read_text())
        if not comparison.get("silhouettePass"):
            issues.append("silhouette_validation_failed")
    except (OSError,ValueError):
        issues.append("comparison_missing_or_invalid")
    issues.extend(["semantic_geometry_review_pending","material_and_physics_validation_pending"])
    report={"schemaVersion":1,"asset":asset.name,"sha256":digest,"registrationReady":False,"blockingIssues":issues}
    (root/"validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    a=p.parse_args()
    print(json.dumps(validate(a.root)))
