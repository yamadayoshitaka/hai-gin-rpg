"""python review_images.py manifest.json output_dir
Uses calibrated compare_views manifest. No automatic resizing for measurement.
"""
import cv2
import numpy as np
import json
import sys
from pathlib import Path

def main(source,out):
    source=Path(source).resolve()
    root=source.parent
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for v in json.loads(source.read_text(encoding="utf-8"))["views"]:
        def read(k,mode):
            p=(root/v[k]).resolve()
            if not p.is_relative_to(root):
                raise ValueError("Invalid input path")
            a=cv2.imread(str(p),mode)
            if a is None:
                raise ValueError("Missing "+k)
            return a
        name=v["id"]
        if name not in ("front","back","left","right"):
            continue
        a=read("reference",1)
        b=read("candidate",1)
        m=read("reference_mask",0)>127
        n=read("candidate_mask",0)>127
        if a.shape!=b.shape or a.shape[:2]!=m.shape or m.shape!=n.shape:
            raise ValueError("Calibration mismatch")
        err=np.full_like(a,240)
        err[m&n]=(120,120,120)
        err[m&~n]=(0,0,255)
        err[n&~m]=(255,100,0)
        if not cv2.imwrite(str(out/(name+"_error.png")),err):
            raise IOError("Error map write failed")
        panels=[]
        for label,im in [("Reference",a),("Candidate",b),("Red: missing / Blue: excess",err)]:
            h,w=im.shape[:2]
            factor=min(1,640/max(h,w))
            panel=cv2.resize(im,(max(1,round(w*factor)),max(1,round(h*factor))),interpolation=cv2.INTER_AREA)
            panel=cv2.copyMakeBorder(panel,32,0,0,0,cv2.BORDER_CONSTANT,value=(245,245,245))
            cv2.putText(panel,label,(6,21),cv2.FONT_HERSHEY_SIMPLEX,0.45,(30,30,30),1,cv2.LINE_AA)
            panels.append(panel)
        row=np.hstack(panels)
        cv2.imwrite(str(out/(name+"_comparison.jpg")),row,[cv2.IMWRITE_JPEG_QUALITY,95])
        rows.append((name,row))
    if {n for n,_ in rows}!={"front","back","left","right"} or len(rows)!=4:
        raise ValueError("Four unique views required")
    width=max(r.shape[1] for _,r in rows)
    sheet=np.vstack([cv2.copyMakeBorder(r,0,0,0,width-r.shape[1],cv2.BORDER_CONSTANT,value=(245,245,245)) for _,r in rows])
    if not cv2.imwrite(str(out/"comparison.jpg"),sheet,[cv2.IMWRITE_JPEG_QUALITY,95]):
        raise IOError("Review write failed")

if __name__=="__main__":
    main(*sys.argv[1:])
