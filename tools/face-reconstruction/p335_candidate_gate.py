import json,struct,hashlib,sys,os
from pathlib import Path
from PIL import Image
O=Path("work/p321");p=O/"audit.json";a=json.loads(p.read_text())
try:
    assert a.get("experiment")=="P335" and a.get("processing_complete") and a.get("source64_complete") is False
    required=["split_review.jpg","boundary_trace_review.jpg","bald_review.jpg","source_overlay_review.jpg","integrated_review.jpg","action_review.jpg","viseme_review.jpg","Lucia_P335_CANDIDATE.blend","Lucia_P335_CANDIDATE.glb","regression.json","part_feedback.json","angle_interpolation.json","angle_interpolation_review.jpg","source_correction_review.jpg","source_correction.json","global_assembly_review.jpg","before_surface_review.jpg","crown_review.jpg","nape_review.jpg","hair_review.jpg","shape_only_review.jpg","texture_before_after.jpg","texture_unlit_review.jpg","design/lucia_design_sheet.png","design/guide.json"]
    for n in required:
        q=O/n;assert q.is_file() and q.stat().st_size>0,n
        if q.suffix==".jpg":
            with Image.open(q) as im:im.verify()
    src=json.loads((O/"source_correction.json").read_text())
    assert src["raw_preserved"] and len(src["views"])==6 and all(x["iterations"] for x in src["views"].values())
    interp=json.loads((O/"angle_interpolation.json").read_text())
    assert interp["step_degrees"]==1 and interp["total_directions"]==360
    assert len(interp["synthetic_angles"])==354
    assert len({int(x["angle"]) for x in interp["synthetic_angles"]}|{int(x) for x in interp["observed_angles"]})==360
    assert all((O/x["image"]).is_file() for x in interp["synthetic_angles"])
    feedback=json.loads((O/"part_feedback.json").read_text())
    assert feedback["dense_angular_evaluation"]["all_directions_evaluated"]==360
    assert all(k in feedback for k in ("global_neutral_recovery","global_parts_recovery","global_hair_recovery","final_assembly_audit","continuous_surface","hair_coverage"))
    design=json.loads((O/"design/guide.json").read_text())
    assert design["designed_cells"]==20 and design["depth_is_estimated"] and len(design["sheet_cells"])==60
    assert "source_depth_fit" in feedback and a["stages"]["source_design_loaded"]=="done"
    q=O/"Lucia_P335_CANDIDATE.glb"
    with q.open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12));assert magic==b"glTF" and ver==2 and total==q.stat().st_size
        size,typ=struct.unpack("<I4s",f.read(8));assert typ==b"JSON";doc=json.loads(f.read(size))
    names={x.get("name","") for x in doc.get("animations",[])}
    assert set("AIUEO")<=names and {"blink","hair_sway"}<=names,"missing exported motion clips: "+str(names)
    assert len(doc.get("textures",[]))>=2 and len(doc.get("meshes",[]))>1
    assert len(a.get("reimport_textures",[]))>=2
    assert all("bufferView" in im for im in doc.get("images",[])), "external texture reference"
    assert feedback["hair_coverage"][-1]["directions"]==360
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
