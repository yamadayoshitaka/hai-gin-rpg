"""Synthetic evidence manifest checks; no Blender or CI required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from candidate_evidence_v4 import REQUIRED,collect

def main():
    with TemporaryDirectory() as temp:
        root=Path(temp)
        incomplete=collect(root)
        assert len(incomplete["missing"])==len(REQUIRED)
        for name in REQUIRED:
            (root/name).write_bytes(b"test GLB" if name.endswith(".glb") else b"test")
        data={"roundtrip.json":{"passed":True},
              "skin_glb_audit.json":{"issues":[]},
              "landmark_metrics.json":{"landmark_mean":.12},
              "cheek_diagnostics.json":{"cheeks":{}},
              "hair_diagnostics.json":{"hair_pixel_count":0}}
        for name,content in data.items():
            (root/name).write_text(json.dumps(content))
        complete=collect(root)
        assert complete["evidence_complete"] and not complete["approved"]
        data["roundtrip.json"]["passed"]=False
        (root/"roundtrip.json").write_text(json.dumps(data["roundtrip.json"]))
        assert not collect(root)["evidence_complete"]
        data["roundtrip.json"]["passed"]=True
        (root/"roundtrip.json").write_text(json.dumps(data["roundtrip.json"]))
        data["roundtrip.json"].pop("passed")
        (root/"roundtrip.json").write_text(json.dumps(data["roundtrip.json"]))
        assert not collect(root)["evidence_complete"]
        data["roundtrip.json"]["passed"]=True
        (root/"roundtrip.json").write_text(json.dumps(data["roundtrip.json"]))
        data["landmark_metrics.json"]["landmark_mean"]=float("nan")
        (root/"landmark_metrics.json").write_text(json.dumps(data["landmark_metrics.json"]))
        assert not collect(root)["evidence_complete"]
        data["landmark_metrics.json"]["landmark_mean"]=.12
        (root/"landmark_metrics.json").write_text(json.dumps(data["landmark_metrics.json"]))
        data["skin_glb_audit.json"]["issues"]=["Bad UV"]
        (root/"skin_glb_audit.json").write_text(json.dumps(data["skin_glb_audit.json"]))
        assert not collect(root)["evidence_complete"]
    print("candidate evidence regression PASS")

if __name__=="__main__":main()
