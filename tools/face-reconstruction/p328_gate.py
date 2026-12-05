import json,struct,hashlib,sys,os
from pathlib import Path
from PIL import Image
O=Path("work/p321");p=O/"audit.json";a=json.loads(p.read_text())
try:
    assert a.get("experiment")=="P328" and a.get("processing_complete")
    required=["split_review.jpg","boundary_trace_review.jpg","bald_review.jpg","source_overlay_review.jpg","integrated_review.jpg","action_review.jpg","viseme_review.jpg","Lucia_P328_REVIEW.blend","Lucia_P328_REVIEW.glb","regression.json","part_feedback.json","angle_interpolation.json","angle_interpolation_review.jpg"]
    for n in required:
        q=O/n;assert q.is_file() and q.stat().st_size>0,n
        if q.suffix==".jpg":
            with Image.open(q) as im:im.verify()
    q=O/"Lucia_P328_REVIEW.glb"
    with q.open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12));assert magic==b"glTF" and ver==2 and total==q.stat().st_size
        size,typ=struct.unpack("<I4s",f.read(8));assert typ==b"JSON";doc=json.loads(f.read(size))
    names={x.get("name","") for x in doc.get("animations",[])}
    assert set("AIUEO")<=names and {"blink","hair_sway"}<=names,"missing exported motion clips: "+str(names)
    assert doc.get("textures") and len(doc.get("meshes",[]))>1
    a["glb_manifest"]={"meshes":len(doc["meshes"]),"animations":len(names),"names":sorted(names)}
    a["run_id"]=os.environ["GITHUB_RUN_ID"];a["commit"]=os.environ["GITHUB_SHA"]
    a["artifact_gate"]=True
    a["quality_pass"]=all(a["quality_gates"].values())
    a["releaseApproved"]=False
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("quality_pass="+str(a["quality_pass"]).lower()+"\n")
    print("QUALITY",a["quality_gates"],"ANIMATIONS",sorted(names))
    if not a["quality_pass"]:sys.exit(2)
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False);raise
finally:p.write_text(json.dumps(a,indent=2))
