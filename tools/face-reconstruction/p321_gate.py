"""P321 fail-closed gate: processing and external quality approval are separate."""
from pathlib import Path
import json,sys,hashlib,struct
from PIL import Image
O=Path("work/p321");p=O/"audit.json"
a=json.loads(p.read_text()) if p.exists() else {"experiment":"P321","stages":{}}
def save():p.write_text(json.dumps(a,indent=2,ensure_ascii=False))
try:
    stages=["input","split","six_view_calibration","feature_measurement","head_geometry","texture_projection","bald_render","parts_candidate","hair_candidate","motion_candidate","action_render","glb_export","glb_reimport"]
    assert all(a["stages"].get(s)=="done" for s in stages), "missing stages: "+str([s for s in stages if a["stages"].get(s)!="done"])
    assert len(a["cells"])==34 and a["api_calls"]==0
    required=["split_review.jpg","bald_review.jpg","integrated_review.jpg","action_review.jpg","source_overlay_review.jpg","INCOMPLETE.glb","INCOMPLETE.blend","textures/skin_4096.png","regression.json","run.log"]
    for n in required:
        q=O/n;assert q.is_file() and q.stat().st_size>0,"missing "+n
        if q.suffix in (".jpg",".png"):
            with Image.open(q) as im:
                if q.suffix==".jpg":assert im.format=="JPEG"
                if n.startswith("textures/"):assert im.size==(4096,4096)
                im.verify()
    with (O/"INCOMPLETE.glb").open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12));assert magic==b"glTF" and ver==2 and total==(O/"INCOMPLETE.glb").stat().st_size
        size,typ=struct.unpack("<I4s",f.read(8));assert typ==b"JSON"
        doc=json.loads(f.read(size))
    assert len(doc.get("meshes",[]))>1 and doc.get("textures") and doc.get("animations"),"missing actual GLB components"
    a["glb_manifest"]={"meshes":len(doc["meshes"]),"animations":[x.get("name") for x in doc["animations"]],"skins":len(doc.get("skins",[]))}
    a["artifacts"]={n:{"bytes":(O/n).stat().st_size,"sha256":hashlib.sha256((O/n).read_bytes()).hexdigest()} for n in required}
    a["stages"]["artifact_gate"]="done";a["processing_complete"]=True
    a.update(status="processing_complete_quality_incomplete",quality_pass=False,releaseApproved=False)
    save()
    print("Blender candidate produced; quality INCOMPLETE; no registry publication")
except Exception as e:
    a.update(status="failure",processing_complete=False,quality_pass=False,releaseApproved=False,error=str(e));save();raise
sys.exit(2)
