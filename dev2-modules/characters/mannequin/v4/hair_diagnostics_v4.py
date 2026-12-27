"""Hair occupancy from paired renders; reports evidence, not an identity score.

The difference is restricted to the upper head and temple region, avoiding
the mouth/torso. Both renders MUST use the same exported GLB and camera.
"""
import numpy as np
from PIL import Image

def analyze(hair_on, hair_off, landmarks, threshold=.065):
    on=np.asarray(Image.open(hair_on).convert("RGB"),dtype=np.float32)/255
    off=np.asarray(Image.open(hair_off).convert("RGB"),dtype=np.float32)/255
    if on.shape!=off.shape or on.ndim!=3 or on.shape[2]!=3:
        raise ValueError("Hair comparison requires equal RGB images")
    h,w=on.shape[:2]
    eyes=[landmarks[k] for k in ("left_eye_outer","right_eye_outer")]
    chin=landmarks["chin"]
    eye_y=sum(p[1] for p in eyes)/2
    eye_span=abs(eyes[0][0]-eyes[1][0])
    if not (.05<eye_span<.8 and chin[1]>eye_y):
        raise ValueError("Implausible head landmarks")
    center_x=(eyes[0][0]+eyes[1][0])/2
    x0=max(0,int((center_x-eye_span*.95)*w))
    x1=min(w,int((center_x+eye_span*.95)*w))
    y0=max(0,int((eye_y-eye_span*1.1)*h))
    y1=min(h,int((eye_y+eye_span*.55)*h))
    if x1<=x0 or y1<=y0:raise ValueError("Invalid hair ROI")
    delta=np.mean(np.abs(on[y0:y1,x0:x1]-off[y0:y1,x0:x1]),axis=2)
    mask=delta>threshold
    rows=np.any(mask,axis=1)
    cols=np.any(mask,axis=0)
    return {"roi_pixels":[x0,y0,x1,y1],
            "hair_occupancy_fraction":float(mask.mean()),
            "hair_pixel_count":int(mask.sum()),
            "hair_bounds_pixels":([x0+int(np.argmax(cols)),y0+int(np.argmax(rows)),
                                   x0+int(len(cols)-np.argmax(cols[::-1])),
                                   y0+int(len(rows)-np.argmax(rows[::-1]))]
                                  if mask.any() else None),
            "mean_render_difference":float(delta.mean()),
            "method":"Paired GLB renders; silhouette proxy, not segmentation or identity match"}

def save_difference_mask(hair_on,hair_off,landmarks,output,threshold=.065):
    """Save full-resolution visual evidence for manual hair-silhouette review.

    Pixels outside the same landmark ROI remain zero; this is a render
    difference mask, NOT a semantic hair segmentation.
    """
    on=np.asarray(Image.open(hair_on).convert("RGB"),dtype=np.float32)/255
    off=np.asarray(Image.open(hair_off).convert("RGB"),dtype=np.float32)/255
    if on.shape!=off.shape or on.ndim!=3 or on.shape[2]!=3:
        raise ValueError("Mismatched paired renders")
    roi=analyze(hair_on,hair_off,landmarks,threshold)["roi_pixels"]
    x0,y0,x1,y1=roi
    mask=np.zeros(on.shape[:2],dtype=np.uint8)
    delta=np.mean(np.abs(on[y0:y1,x0:x1]-off[y0:y1,x0:x1]),axis=2)
    mask[y0:y1,x0:x1]=np.where(delta>threshold,255,0).astype(np.uint8)
    Image.fromarray(mask).save(output)
    return int(np.count_nonzero(mask))
