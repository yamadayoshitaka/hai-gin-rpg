"""Execute real existing scheme input gate, independently for each character.
This is a material audit, NOT a completed reconstruction adapter.
No synthetic or upscaled materials, donor head, or unverified approval is accepted.
"""
import json, sys
from pathlib import Path
from p243_image_intake import SPECS, intake
from p251_batch_controller import inspect_group, templates

CAST = ("commander-male", "iris", "lucia", "shion", "garan")
cid=sys.argv[1]
assert cid in CAST
root=Path(__file__).resolve().parents[2]
source=root/"assets/face-input"/cid
out=root/"work/p257-input"
out.mkdir(parents=True,exist_ok=True)
r={"character":cid,"required":84,"format_cells":0,"content_verified":False,
   "generation_allowed":False,"blender_executed_for_character":False,"releaseApproved":False,
   "state":"MATERIALS_PENDING","fixed_templates":templates(root),"groups":{}}
for group,spec in SPECS.items():
    good,bad=inspect_group(source,group,spec)
    r["groups"][group]={"valid":good,"invalid":bad}
    r["format_cells"]+=len(good)
if r["format_cells"]==84:
    try:
        intake(source,out/"normalized"/cid)
        r["state"]="CONTENT_REVIEW_REQUIRED"
    except Exception as e:
        r["state"]="FORMAT_REJECTED"
        r["error"]=str(e)
# Existing registered content review and full Blender reconstruction are not yet implemented.
# Never mark an unavailable adapter or missing evidence as passed.
r["blockers"]=["Full image-content and calibrated multiview reconstruction adapter not implemented",
               "Approved P254 local source archive not yet registered in GitHub"]
(out/(cid+".json")).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({"character":cid,"format_cells":r["format_cells"],"required":84,"state":r["state"]}))
