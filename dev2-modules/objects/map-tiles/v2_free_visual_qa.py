#!/usr/bin/env python3
"""Free offline deterministic image QA (Pillow). Never claims photorealistic approval.

Produces candidate-specific diagnostic feedback for the next design iteration.
A technical pass is not an aesthetic or photorealism pass.
"""
import argparse, json, math
from pathlib import Path
from PIL import Image, ImageStat, ImageFilter

p=argparse.ArgumentParser()
p.add_argument("--evidence-dir",type=Path,required=True)
p.add_argument("--lane",required=True,choices=["terrain","relief","vegetation","water","road","transition","detail"])
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
manifest=json.loads((a.evidence_dir/"render-evidence-manifest.json").read_text())
assert manifest["lane"]==a.lane and manifest["approved"] is False
results=[]
for entry in manifest["results"]:
    path=a.evidence_dir/entry["image"]
    findings=[]
    if not path.is_file():
        findings.append("missing_render")
        stats={}
    else:
        with Image.open(path) as im:
            im.load()
            assert im.format=="PNG"
            rgb=im.convert("RGB")
            gray=rgb.convert("L")
            width,height=rgb.size
            # A near-monochrome/flat image can signal broken geometry, materials or lighting.
            histogram=gray.histogram()
            total=sum(histogram)
            entropy=-sum((n/total)*math.log2(n/total) for n in histogram if n)
            extrema=gray.getextrema()
            contrast=extrema[1]-extrema[0]
            edges=gray.filter(ImageFilter.FIND_EDGES)
            edge_mean=ImageStat.Stat(edges).mean[0]
            means=ImageStat.Stat(rgb).mean
            stats={"width":width,"height":height,"grayscaleEntropyBits":round(entropy,3),
                   "grayscaleRange":contrast,"edgeMean":round(edge_mean,3),
                   "rgbMean":[round(x,2) for x in means]}
            if width<512 or height<384:findings.append("render_resolution_too_low")
            if entropy<2.0:findings.append("low_tonal_diversity_check_geometry_materials_lighting")
            if contrast<45:findings.append("low_contrast_check_lighting_and_surface")
            if max(means)<18:findings.append("underexposed_or_black_render")
            if min(means)>242:findings.append("overexposed_or_white_render")
            if edge_mean<1.5:findings.append("very_low_visible_structure_check_camera_and_mesh")
    status="technical_issue" if findings else "technical_pass_visual_judgment_required"
    results.append({"candidateId":entry["candidateId"],"lane":a.lane,"image":entry["image"],
                    "status":status,"metrics":stats,"diagnostics":findings,
                    "suggestedNextStep":"fix_render_or_material_and_rerender" if findings else "independent_photorealism_review",
                    "photorealApproved":False,"placementAllowed":False,
                    "regressionCountIncremented":False})
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps({"schemaVersion":1,"lane":a.lane,"count":len(results),
    "method":"free_offline_deterministic_image_diagnostics_not_photorealism_judgment",
    "approved":False,"placementAllowed":False,"results":results},ensure_ascii=False,indent=2)+"\n")
print("V2_FREE_IMAGE_QA",a.lane,len(results),"technical_issues",sum(bool(x["diagnostics"]) for x in results))
