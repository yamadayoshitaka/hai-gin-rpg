"""Compare actual 4K render masks against separately registered source masks.
Contract: same orthographic camera, exact 4096 square pixel grid, no resized
render, no generated diagonal target. This gate is not a geometry generator.
"""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from p457_4k_intake import VIEWS,OUT,montage,save_audit

def read_mask(p):
    a=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE)
    assert a is not None and a.shape==(4096,4096),str(p)+" must be an actual registered 4096-square mask"
    return a>127
def main():
    a=json.loads((OUT/"audit.json").read_text())
    a["status"]="BLOCKED_GEOMETRY_NOT_RUN";save_audit(a)
    run=OUT/"registered"
    # Must be produced by the Blender stage, with camera registration and
    # native render resolution verified; not copied from the input masks.
    proof=run/"blender_render_audit.json"
    if not proof.is_file():
        print("P457 blocked: actual 4K eight-view Blender geometry/render stage not available",flush=True)
        return 2
    p=json.loads(proof.read_text())
    assert p.get("source_sha256")==a["source_sha256"]
    assert p.get("actual_blender_render") is True and p.get("render_resolution")==[4096,4096]
    assert set(p.get("registered_views",[]))==set(VIEWS)
    a["geometry_executed"]=True;stats={};maps=[];comparison=[];hair=[];whole=[];seam=[]
    for n in VIEWS:
        target=read_mask(run/n/"target.png");got=read_mask(run/n/"hair.png")
        skin=read_mask(run/n/"skin.png");crown=read_mask(run/n/"crown_region.png")
        neckface=read_mask(run/n/"face_neck_region.png")
        seam_region=read_mask(run/n/"seam_error.png")
        missing=target&~got;extra=got&~target
        on_skin=extra&skin&neckface;missing_crown=missing&crown
        # Separate maps rather than a single aggregate silhouette score.
        rgb=np.full((4096,4096,3),45,np.uint8)
        rgb[target&got]=(155,155,155);rgb[missing]=(235,60,55);rgb[extra]=(60,165,230)
        rgb[on_skin]=(240,170,40);rgb[missing_crown]=(220,70,210);rgb[seam_region]=(60,230,100)
        path=OUT/("p457_error_"+n+".jpg");Image.fromarray(rgb).save(path,quality=96)
        maps.append((path,n))
        stats[n]={"iou":float((target&got).sum()/max(1,(target|got).sum())),
          "missing":int(missing.sum()),"extra":int(extra.sum()),"face_neck_extra":int(on_skin.sum()),
          "crown_missing":int(missing_crown.sum()),"seam_error_pixels":int(seam_region.sum())}
        for f,items in (("source.jpg",comparison),("assembly.jpg",comparison),("assembly.jpg",whole),("hair_only.jpg",hair),("seam.jpg",seam)):
            path=run/n/f
            with Image.open(path) as im:assert im.size==(4096,4096),str(path)
            items.append((path,n+" "+f))
    for items,label,cols in ((maps,"error_map",4),(comparison,"eight_view_comparison",2),(hair,"hair_only",4),(whole,"assembly",4),(seam,"seam",4)):
        montage(items,OUT/("p457_"+label+"_review.jpg"),cols=cols,cell=768)
    a["eight_view_metrics"]=stats
    # Review images alone do not demonstrate before/after improvement.
    a["status"]="REVIEW_REQUIRED";save_audit(a)
    return 2
if __name__=="__main__":sys.exit(main())
