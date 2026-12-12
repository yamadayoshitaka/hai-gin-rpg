"""First integrated geometry stage; deliberately blocks incomplete anatomy export."""
from pathlib import Path
import json
import bpy
import numpy as np
from PIL import Image
from masks import process
from calibration import prepare_views, propose
from geometry import carve, surface
from regression import regress
from output import reviews

def reconstruct_head(cells, out, bounds):
    out=Path(out)
    selected=[]
    for cell in cells:
        if cell["group"]!="bald" or not cell.get("geometry_reference",False):
            continue
        rgb=np.asarray(Image.open(cell["processed_file"]).convert("RGB"))
        mask,measurement=process(rgb,out/"masks"/cell["id"])
        selected.append(dict(cell,rgb=rgb,mask=mask))
        (out/"masks"/cell["id"]/"measurement.json").write_text(json.dumps(measurement),encoding="utf-8")
    views=prepare_views(selected)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    occupancy,axes=carve([(v["mask"],v["projection"]) for v in views.values()],bounds)
    head=surface("head_candidate",occupancy,axes)
    report=regress([head],views,propose,out/"regression",limit=1000,seconds=300)
    (out/"head_regression.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"head_candidate.blend").resolve()))
    reviews([head],out/"head_review")
    return head,views,report
