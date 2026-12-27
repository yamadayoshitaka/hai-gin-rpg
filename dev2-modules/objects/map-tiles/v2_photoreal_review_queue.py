#!/usr/bin/env python3
"""Create evidence-linked per-candidate human photoreal review queue. Never auto-approve."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--evidence-dir",type=Path,required=True)
p.add_argument("--combined",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
manifest=json.loads((a.evidence_dir/"render-evidence-manifest.json").read_text())
combined=json.loads(a.combined.read_text())
assert manifest["lane"]==combined["lane"] and manifest["approved"] is False
diagnostics={x["candidateId"]:x for x in combined["candidates"]}
# Deterministic triage hypotheses are NOT AI vision verdicts. Actual PNG review remains mandatory.
LANE_FAILURES={
 "terrain":("flat_uniform_ground","introduce_biome_specific_ground_material_and_microgeometry"),
 "relief":("smooth_undifferentiated_geology","differentiate_erosion_strata_silhouette_and_rock_snow"),
 "vegetation":("symbolic_foliage_geometry","replace_primitives_with_species_specific_leaf_branch_meshes"),
 "water":("opaque_flat_water","improve_water_normals_refraction_and_shoreline_geometry"),
 "road":("uniform_path_surface","add_ruts_wear_aggregate_and_bank_transitions"),
 "transition":("hard_material_boundary","blend_adjacent_biomes_with_geometry_and_material_masks"),
 "detail":("simplified_landmark_geometry","replace_placeholder_forms_with_anatomically_plausible_shapes")
}
rows=[]
seen=set()
for item in manifest["results"]:
 cid=item["candidateId"]
 assert cid in diagnostics and cid not in seen
 seen.add(cid)
 png=a.evidence_dir/item["image"]
 assert png.is_file() and png.stat().st_size>1000
 qa=diagnostics[cid]
 rows.append({"candidateId":cid,"lane":manifest["lane"],"render":item["image"],
  "renderSha256":hashlib.sha256(png.read_bytes()).hexdigest(),
  "imageDiagnostics":qa.get("imageDiagnostics",[]),
  "mobileFlags":qa.get("mobileFlags",[]),
  "technicalImagePass":qa["technicalImagePass"],
  "mobileStaticScreenPass":qa["mobileStaticScreenPass"],
  "recommendedRepairs":qa["regressionActions"],
  "visualTriageHypothesis":LANE_FAILURES[manifest["lane"]][0],
  "visualTriageRepair":LANE_FAILURES[manifest["lane"]][1],
  "visualTriageSource":"prior actual-render seven-lane review; requires new PNG verification",
  "aiVisualReviewStatus":"awaiting_actual_image_inspection",
  "aiVisualReviewEvidence":None,
  "lodReviewStatus":{"near":"pending","mid":"pending","far":"pending"},
  "photorealReview":"pending","humanReviewEvidence":None,
  "photorealApproved":False,"placementAllowed":False,"twoDWriteAllowed":False})
assert seen==set(diagnostics)
result={"schemaVersion":1,"lane":manifest["lane"],"count":len(rows),
 "reviewRequired":True,"photorealApproved":False,"twoDWriteAllowed":False,
 "candidates":sorted(rows,key=lambda x:x["candidateId"])}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
print("V2_PHOTOREAL_REVIEW_QUEUE",result["lane"],len(rows))
