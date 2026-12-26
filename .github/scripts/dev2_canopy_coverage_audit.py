#!/usr/bin/env python3
"""Research-only camera-matched vegetation color coverage audit; never approves assets."""
import argparse
import json
from pathlib import Path
from PIL import Image

TARGETS = (0.60, 0.35, 0.20)

def vegetation_pixels(path):
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        data = rgb.get_flattened_data() if hasattr(rgb, "get_flattened_data") else rgb.getdata()
        count = sum(1 for r,g,b in data
                    if max(r,g,b)-min(r,g,b)>=15 and max(r,g,b)<220 and g>=r-18)
        return count, rgb.width*rgb.height

def audit(root):
    original=json.loads((root/"rebuild-review.json").read_text())
    parts=original.get("parts",[])
    if not parts:
        raise ValueError("EMPTY_PARTS")
    results=[]
    for part in parts:
        folder=root/f"part-{part['index']:03d}"
        views=[]
        for view in ("front","rear"):
            source_count,size=vegetation_pixels(folder/f"source-{view}.png")
            if source_count<max(100,int(size*.0001)):
                views.append({"view":view,"sourceCoveragePixels":source_count,
                              "inconclusive":True,"reason":"INSUFFICIENT_SOURCE_COLOR"})
                continue
            levels=[]
            for i,target in enumerate(TARGETS):
                count,n=vegetation_pixels(folder/f"lod{i}-{view}.png")
                if n!=size:
                    raise ValueError(f"IMAGE_SIZE_MISMATCH:{folder}:{view}:lod{i}")
                fraction=round(count/source_count,4)
                levels.append({"lod":i,"coloredPixels":count,"sourceFraction":fraction,
                               "diagnosticTarget":target,"densityShortfall":fraction<target})
            views.append({"view":view,"sourceCoveragePixels":source_count,
                          "inconclusive":False,"levels":levels})
        results.append({"partIndex":part["index"],"sourceName":part["sourceName"],
                        "sourceTriangles":part.get("sourceTriangles"),
                        "views":views,"lods":part.get("lods",[])})
    return {"asset":original.get("asset"),"canopyReview":results,
            "approved":False,"placementAllowed":False,
            "visualReviewRequired":True,"devicePerformanceVerified":False,
            "notice":"Fixed-camera colored-pixel coverage is research-only; human visual inspection and Pixel 8a tests remain mandatory."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    report=audit(args.root)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    for part in report["canopyReview"]:
        for view in part["views"]:
            if view["inconclusive"]:
                print(part["sourceName"],view["view"],"inconclusive")
            else:
                print(part["sourceName"],view["view"],
                      " ".join(f"lod{x['lod']}={x['sourceFraction']:.1%}" for x in view["levels"]))
if __name__=="__main__":
    main()
