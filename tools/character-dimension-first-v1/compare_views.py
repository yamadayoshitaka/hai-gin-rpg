"""CPU OpenCV regression. python compare_views.py manifest.json report.json
manifest.views: [{id,reference,candidate,reference_mask,candidate_mask,mm_per_pixel}]
Images must share an externally calibrated orthographic frame; masks are explicit.
thresholds: {min_iou,max_mean_contour_mm,max_mean_delta_e76}
"""
import cv2
import numpy as np
import json
import sys
from pathlib import Path

def compare(root,v):
    def read(key,mode):
        p=(root/v[key]).resolve()
        if not p.is_relative_to(root):
            raise ValueError("Path outside input root")
        im=cv2.imread(str(p),mode)
        if im is None:
            raise ValueError("Unreadable "+key)
        return im
    a=read("reference",cv2.IMREAD_COLOR)
    b=read("candidate",cv2.IMREAD_COLOR)
    m=read("reference_mask",cv2.IMREAD_GRAYSCALE)>127
    n=read("candidate_mask",cv2.IMREAD_GRAYSCALE)>127
    if a.shape!=b.shape or a.shape[:2]!=m.shape or m.shape!=n.shape or not m.any() or not n.any():
        raise ValueError("Unaligned or empty inputs")
    scale=float(v["mm_per_pixel"])
    if not np.isfinite(scale) or scale<=0:
        raise ValueError("Invalid calibration")
    overlap=m&n
    union=m|n
    def edge(mask):
        u=mask.astype(np.uint8)
        return (u-cv2.erode(u,np.ones((3,3),np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0)).astype(bool)
    e,f=edge(m),edge(n)
    d1=cv2.distanceTransform((~e).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    d2=cv2.distanceTransform((~f).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    distances=np.concatenate([d1[f],d2[e]])*scale
    lab1=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
    lab2=cv2.cvtColor(b.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
    delta=np.linalg.norm(lab1-lab2,axis=2)
    return {"id":v["id"],"iou":float(overlap.sum()/union.sum()),"mean_contour_mm":float(distances.mean()),"p95_contour_mm":float(np.percentile(distances,95)),"mean_delta_e76":float(delta[overlap].mean()) if overlap.any() else None}

def main(source,target):
    source=Path(source).resolve()
    data=json.loads(source.read_text(encoding="utf-8"))
    views=data["views"]
    ids=[v["id"] for v in views]
    if len(ids)!=len(set(ids)) or not {"front","back","left","right"}.issubset(ids):
        raise ValueError("Four distinct required views")
    t=data["thresholds"]
    limits=[float(t[k]) for k in ("min_iou","max_mean_contour_mm","max_mean_delta_e76")]
    if not all(np.isfinite(limits)) or not 0<=limits[0]<=1 or min(limits[1:])<0:
        raise ValueError("Invalid thresholds")
    results=[compare(source.parent,v) for v in views]
    for r in results:
        r["passed"]=r["iou"]>=limits[0] and r["mean_contour_mm"]<=limits[1] and r["mean_delta_e76"] is not None and r["mean_delta_e76"]<=limits[2]
    passed=all(r["passed"] for r in results)
    target=Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps({"passed":passed,"views":results},indent=2,allow_nan=False),encoding="utf-8")
    return passed

if __name__=="__main__":
    sys.exit(0 if main(*sys.argv[1:]) else 2)
