"""Validate actual neutral stage evidence; full pipeline remains unapproved."""
import json,sys,struct,hashlib
from pathlib import Path
from PIL import Image
O=Path("work/p321");p=O/"audit.json";a=json.loads(p.read_text())
try:
    assert a.get("experiment")=="P323" and a.get("neutral_processing_complete") is True
    assert all(a["stages"].get(k)=="done" for k in ("input","split","head_geometry","texture_projection","bald_render","neutral_glb_export","neutral_glb_reimport"))
    assert len(a["cells"])==34 and a["api_calls"]==0
    names=("bald_review.jpg","clay_review.jpg","flat_texture_review.jpg","source_overlay_review.jpg","NEUTRAL_REVIEW.glb","NEUTRAL_REVIEW.blend","regression.json","textures/skin_4096.png")
    for n in names:
        q=O/n;assert q.is_file() and q.stat().st_size>0,n
        if q.suffix in (".jpg",".png"):
            with Image.open(q) as im:im.verify()
    with (O/"NEUTRAL_REVIEW.glb").open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12));assert magic==b"glTF" and ver==2 and total==(O/"NEUTRAL_REVIEW.glb").stat().st_size
    a["neutral_artifacts"]={n:{"bytes":(O/n).stat().st_size,"sha256":hashlib.sha256((O/n).read_bytes()).hexdigest()} for n in names}
    a["neutral_artifact_gate"]="pass"
    a.update(status="neutral_review_pending_quality",quality_pass=False,releaseApproved=False,processing_complete=False)
    print("Neutral processing complete; downstream blocked. Failed/pending gates:",[k for k,v in a["neutral_gates"].items() if not v])
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False);raise
finally:p.write_text(json.dumps(a,indent=2))
sys.exit(2)
