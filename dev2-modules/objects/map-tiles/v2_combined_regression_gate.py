#!/usr/bin/env python3
"""Fail-closed combined photoreal, technical and mobile candidate regression queue."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--visual",type=Path,required=True)
p.add_argument("--mobile",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
visual=json.loads(a.visual.read_text())
mobile=json.loads(a.mobile.read_text())
assert visual["lane"]==mobile["lane"]
v={x["candidateId"]:x for x in visual["results"]}
m={}
for x in mobile["results"]:m.setdefault(x["candidateId"],[]).append(x)
assert set(v)==set(m)
out=[]
for cid in sorted(v):
 item=v[cid];assets=m[cid]
 flags=sorted({flag for x in assets for flag in x["flags"]})
 image_diagnostics=sorted(set(item.get("diagnostics",[])))
 technical=item["status"]=="technical_pass_visual_judgment_required"
 mobile_pass=all(x["screeningPass"] for x in assets)
 actions=[]
 if not technical:actions.append("inspect_rendering_and_rebuild_geometry_or_PBR_as_needed")
 if "low_tonal_diversity_check_geometry_materials_lighting" in image_diagnostics:actions.append("increase_material_color_variation_and_surface_detail")
 if "very_low_visible_structure_check_camera_and_mesh" in image_diagnostics:actions.append("increase_visible_geometry_structure_and_silhouette")
 if "low_contrast_check_lighting_and_surface" in image_diagnostics:actions.append("improve_surface_relief_and_light_response")
 if "no_image_based_pbr_textures" in flags:actions.append("add_licensed_photo_based_PBR_and_reinspect_real_render")
 if any("triangle" in f for f in flags):actions.append("simplify_mesh_and_regenerate_near_mid_far_LOD")
 if any("size" in f or "texture" in f for f in flags):actions.append("compress_textures_or_mesh_and_recheck_visual_fidelity")
 if "missing_material" in flags:actions.append("repair_materials")
 if not actions:actions.append("await_human_photoreal_and_real_device_validation")
 out.append({"candidateId":cid,"technicalImagePass":technical,
  "mobileStaticScreenPass":mobile_pass,"mobileFlags":flags,"imageDiagnostics":image_diagnostics,
  "photorealApproved":False,"pixel8aDevicePass":None,
  "sceneWidePerformancePass":None,"placementAllowed":False,
  "regressionRequired":not technical or not mobile_pass,
  "regressionActions":actions,"automaticApprovalProhibited":True})
result={"lane":visual["lane"],"candidates":out,"count":len(out),
 "staticScreenPassed":sum(x["technicalImagePass"] and x["mobileStaticScreenPass"] for x in out),
 "photorealApproved":False,"deviceValidated":False,"placementAllowed":False,
 "regressionPolicy":"joint quality and mobile constraints; preserve 5 genuine redesign revisions per candidate"}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
print("V2_COMBINED_REGRESSION",result["lane"],result["staticScreenPassed"],"/",len(out))
