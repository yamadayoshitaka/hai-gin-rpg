"""Paired-render cheek brightness diagnostic; cannot identify material/normal root cause."""
import numpy as np
from PIL import Image

def diagnose(hair_on, hair_off, landmarks):
    on=np.asarray(Image.open(hair_on).convert("RGB"),dtype=np.float32)/255.
    off=np.asarray(Image.open(hair_off).convert("RGB"),dtype=np.float32)/255.
    if on.shape != off.shape:raise ValueError("Paired renders have different dimensions")
    h,w=on.shape[:2]
    eyes=[landmarks[k] for k in ("left_eye_outer","right_eye_outer")]
    mouth=[landmarks[k] for k in ("mouth_left","mouth_right")]
    eye_y=sum(p[1] for p in eyes)/2
    mouth_y=sum(p[1] for p in mouth)/2
    if not mouth_y>eye_y:raise ValueError("Invalid cheek landmark ordering")
    samples={}
    for side,eye,m in zip(("left","right"),eyes,mouth):
        cx=(eye[0]+m[0])/2;cy=eye_y*.36+mouth_y*.64
        rx=max(2,int(abs(eye[0]-m[0])*w*.22))
        ry=max(2,int((mouth_y-eye_y)*h*.15))
        x,y=int(cx*w),int(cy*h)
        x0,x1=max(0,x-rx),min(w,x+rx+1)
        y0,y1=max(0,y-ry),min(h,y+ry+1)
        if x1<=x0 or y1<=y0:raise ValueError("Cheek sample outside image")
        def luminance(a):
            return float(np.mean(a[y0:y1,x0:x1,:]@np.array([.2126,.7152,.0722])))
        a,b=luminance(on),luminance(off)
        samples[side]={"hair_on_luma":round(a,5),"hair_off_luma":round(b,5),
                       "hair_occlusion_delta":round(b-a,5),
                       "suspected_hair_shadow":bool(b-a>.07),
                       "roi_pixels":[x0,y0,x1,y1]}
    return {"cheeks":samples,"interpretation":"Positive hair_off - hair_on suggests hair shadow; other causes require normal/material inspection. Not a quality pass."}
