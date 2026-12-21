"""Compare alpha silhouettes from references and aligned orthographic renders."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np

def mask(path):
    im=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim!=3 or im.shape[2]!=4:
        raise ValueError(f"RGBA image required: {path}")
    m=(im[:,:,3]>=128).astype(np.uint8)
    if not m.any() or m.all():
        raise ValueError(f"Invalid silhouette: {path}")
    return m

def compare(root,renders,threshold):
    root,renders=Path(root),Path(renders)
    if not 0<threshold<=1:
        raise ValueError("Invalid threshold")
    views={}
    missing=[]
    for name in ("front","right","back","left"):
        source=root/name/"foreground.png"
        if not source.exists():
            continue
        target=renders/(name+".png")
        if not target.exists():
            missing.append(name)
            continue
        a,b=mask(source),mask(target)
        if a.shape!=b.shape:
            raise ValueError("Reference and render must share calibrated framing and resolution")
        intersection=int(np.logical_and(a,b).sum())
        union=int(np.logical_or(a,b).sum())
        iou=intersection/union
        views[name]={"iou":iou,"missingForegroundPx":int(np.logical_and(a,1-b).sum()),"excessForegroundPx":int(np.logical_and(b,1-a).sum()),"pass":iou>=threshold}
    result={"views":views,"missingViews":missing,"threshold":threshold,"silhouettePass":bool(views) and not missing and {"front","right"}<=views.keys() and all(v["pass"] for v in views.values()),"requiresGeometryReview":True,"automaticCorrectionApplied":False}
    (root/"comparison.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("renders")
    p.add_argument("--threshold",type=float,default=0.85)
    a=p.parse_args()
    print(json.dumps(compare(a.root,a.renders,a.threshold)))
