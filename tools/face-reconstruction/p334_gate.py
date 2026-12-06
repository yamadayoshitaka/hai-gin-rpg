import json,struct,hashlib,sys,os
from pathlib import Path
from PIL import Image
O=Path("work/p321");p=O/"audit.json";a=json.loads(p.read_text())
try:
    assert a.get("experiment")=="P334" and a.get("processing_complete")
    required=["split_review.jpg","boundary_trace_review.jpg","bald_review.jpg","source_overlay_review.jpg","integrated_review.jpg","action_review.jpg","viseme_review.jpg","Lucia_P334_REVIEW.blend","Lucia_P334_REVIEW.glb","regression.json","part_feedback.json","angle_interpolation.json","angle_interpolation_review.jpg","source_correction_review.jpg","source_correction.json","global_assembly_review.jpg","before_surface_review.jpg","crown_review.jpg","nape_review.jpg","hair_review.jpg","shape_only_review.jpg","texture_before_after.jpg","texture_unlit_review.jpg","design/lucia_design_sheet.png","design/guide.json"]
    for n in required:
        q=O/n;assert q.is_file() and q.stat().st_size>0,n
        if q.suffix==".jpg":
            with Image.open(q) as im:im.verify()
    for n in ("high_resolution_review.jpg","high_resolution.json","final_8_direction_review.jpg","textures/skin_4k_atlas.png","textures/hair_4k_atlas.png"):
        assert (O/n).is_file() and (O/n).stat().st_size>0,n
    for n in ("skin_4k_atlas.png","hair_4k_atlas.png"):
        with Image.open(O/"textures"/n) as im:assert im.size==(4096,4096),n
    for n in ("parts_candidate","skin_4k_atlas_uv_complete","hair_geometry_before_atlas","hair_4k_atlas_uv_complete"):
        assert a["stages"].get(n)=="done",n
    for n in ("retopology_before_clay.jpg","retopology_after_clay.jpg","retopology_before_overlay.jpg","retopology_after_overlay.jpg","retopology_regression.json","retopology_checkpoint.blend"):
        assert (O/n).is_file() and (O/n).stat().st_size>0,n
    for n in ("local_patch_review.jpg","local_patch_scores.json","local_patch_candidate_summary.json","retopology_before.blend"):
        assert (O/n).is_file() and (O/n).stat().st_size>0,n
    retopo=json.loads((O/"retopology_regression.json").read_text())
    patches=json.loads((O/"local_patch_scores.json").read_text())
    candidates=json.loads((O/"local_patch_candidate_summary.json").read_text())
    assert retopo["patch_count"]==len(patches)==36 and len({q["id"] for q in patches})==36
    assert retopo["candidate_count"]==len(candidates) and candidates
    a["quality_gates"]["micro_patch_density_verified"]=any(q["accepted"] and q["area_density_ratio"]>=9.0 for q in patches)
    assert retopo["before_shape_keys"] and retopo["before_uv"] and retopo["iterations"]
    assert a["stages"].get("local_retopology")=="done"
    a["quality_gates"]["local_retopology_improved"]=retopo["accepted_count"]>0 and retopo["selected"]["nonmanifold_edges"]==0
    proj=json.loads((O/"triangle_projection_audit.json").read_text())
    assert all(proj[k]["triangle_count"]>0 and proj[k]["uv_raster_fraction"]>0 for k in ("skin","hair"))
    tiles=proj["hair"]["object_uv_tiles"]
    assert len(tiles)>1 and len({tuple(q["tile"]) for q in tiles})==len(tiles)
    a["quality_gates"]["triangle_uv_projection_evidence"]=all(proj[k]["source_supported_fraction"]>0 for k in ("skin","hair"))
    fair=json.loads((O/"p235_style_fairing.json").read_text())
    assert fair["candidate_count"]==20 and len(fair["actual_render_checks"])==4
    assert all(len(q["views"])==6 for q in fair["actual_render_checks"])
    src=json.loads((O/"source_correction.json").read_text())
    assert src["raw_preserved"] and len(src["views"])==6 and all(x["iterations"] for x in src["views"].values())
    interp=json.loads((O/"angle_interpolation.json").read_text())
    assert interp["step_degrees"]==1 and interp["total_directions"]==360
    assert len(interp["synthetic_angles"])==354
    assert len({int(x["angle"]) for x in interp["synthetic_angles"]}|{int(x) for x in interp["observed_angles"]})==360
    assert all((O/x["image"]).is_file() for x in interp["synthetic_angles"])
    feedback=json.loads((O/"part_feedback.json").read_text())
    # The new anatomical method no longer runs the old Boolean-hull recovery.
    # Validate the evidence actually generated, without converting missing checks to success.
    anatomical=a.get("new_head_method",{}).get("boolean_used") is False
    assert all(k in feedback for k in ("global_parts_recovery","global_hair_recovery","final_assembly_audit","continuous_surface","hair_coverage"))
    if anatomical:
        assert a["stages"].get("continuous_anatomical_base")=="done"
        assert a["new_head_method"]["ear_band_separated"]
        assert a.get("new_hair_method",{}).get("filled_bun") is True
        assert (O/"anatomical_review.jpg").is_file()
        final=feedback["final_assembly_audit"]
        assert final["evaluated_auxiliary_directions"]==354 and final["rendered_angles"]==24
        assert len(a["refined_boundary"])==6
        actual=json.loads((O/"stage_image_regression.json").read_text())
        expected={"01_textured_head","02_skin_texture","03_face_parts","05_hair_geometry","06_hair_texture","09_final_assembly"}
        expected|={"04_skin_post_projection","05_hair_pre_atlas_geometry"}
        expected|={"03_part_"+n for n in ("eye","eyelid","nose_surface","lip_surface","oral","ear")}
        expected|={"05_hair_"+n for n in ("front","side","rear","nape","bun")}
        expected|={"08_motion_"+n for n in ("joy_strong","anger_strong","sad_strong","fun_strong","surprise","confusion","shy","resolve","A","I","U","E","O")}
        assert expected<=set(actual), "missing textured stage evidence"
        for n in expected:
            assert actual[n]["scores"] and (O/(n+"_overlay_review.jpg")).is_file(),n
            assert (O/(n+"_before_overlay_review.jpg")).is_file(),n+" before"
            assert (O/(n+"_after_overlay_review.jpg")).is_file(),n+" after"
            assert len(actual[n].get("history",[]))<=1000,n+" iteration limit"
        high=a.get("high_resolution_inputs",{})
        assert high.get("count")==34 and high.get("min_long_side",0)>=4096
        assert (O/"high_resolution_review.jpg").is_file()
        assert all(max(x["output"])>=4096 and x["native_roundtrip_rgb_mae"]<=8 for x in high["cells"].values())
        a["quality_gates"]["independent_nose_lip_mesh"]=bool(a.get("independent_nose_lip_mesh"))
        a["quality_gates"]["textured_all_stage_90"]=all(actual[n]["pass_90"] and actual[n]["worst_score"]>=.90 for n in expected)
        a["quality_gates"]["independent_360_actual_views"]=False # 354 inferred, not independent observations
        a["quality_gates"]["crown_360_sampled"]=feedback["hair_coverage"][-1].get("directions")==360
    else:
        assert feedback["dense_angular_evaluation"]["all_directions_evaluated"]==360
        assert "global_neutral_recovery" in feedback and "source_depth_fit" in feedback
    design=json.loads((O/"design/guide.json").read_text())
    assert design["designed_cells"]==20 and design["depth_is_estimated"] and len(design["sheet_cells"])==60
    assert a["stages"]["source_design_loaded"]=="done"
    q=O/"Lucia_P334_REVIEW.glb"
    with q.open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12));assert magic==b"glTF" and ver==2 and total==q.stat().st_size
        size,typ=struct.unpack("<I4s",f.read(8));assert typ==b"JSON";doc=json.loads(f.read(size))
    names={x.get("name","") for x in doc.get("animations",[])}
    assert set("AIUEO")<=names and {"blink","hair_sway"}<=names,"missing exported motion clips: "+str(names)
    assert len(doc.get("textures",[]))>=2 and len(doc.get("meshes",[]))>1
    assert len(a.get("reimport_textures",[]))>=2
    assert all(min(x["size"])>=4096 for x in a["reimport_textures"])
    assert a["heroine_scale"]["reference"]=="commander-female_P245_ACTION_REVIEW.glb"
    assert a["quality_gates"]["heroine_p245_face_size_verified"]==a["heroine_scale"]["verified"]
    assert all("bufferView" in im for im in doc.get("images",[])), "external texture reference"
    if not anatomical:assert feedback["hair_coverage"][-1]["directions"]==360
    else:assert feedback["hair_coverage"][-1]["samples"]>0
    a["glb_manifest"]={"meshes":len(doc["meshes"]),"animations":len(names),"names":sorted(names)}
    a["run_id"]=os.environ["GITHUB_RUN_ID"];a["commit"]=os.environ["GITHUB_SHA"]
    a["artifact_gate"]=True
    a["quality_pass"]=all(a["quality_gates"].values())
    a["releaseApproved"]=False
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("quality_pass="+str(a["quality_pass"]).lower()+"\n")
    print("QUALITY",a["quality_gates"],"ANIMATIONS",sorted(names))
    if not a["quality_pass"]:
        a["status"]="full_candidate_quality_incomplete"
        a.pop("error",None)
        a["failed_quality_gates"]=[k for k,v in a["quality_gates"].items() if not v]
        print("QUALITY INCOMPLETE:",a["failed_quality_gates"],flush=True)
        sys.exit(2)
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False);raise
finally:p.write_text(json.dumps(a,indent=2))
