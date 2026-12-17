"""CPU template-guided region proposals, not a trained semantic detector."""
import numpy as np
from scipy import ndimage as ndi

def propose(rgb,foreground,templates,view):
    rgb=np.asarray(rgb,dtype=float);fg=np.asarray(foreground,dtype=bool)
    if rgb.shape!=fg.shape+(3,) or not fg.any():raise ValueError("invalid image or mask")
    yy,xx=np.where(fg);h,w=fg.shape
    y,x=np.indices(fg.shape)
    x=(x-xx.min())/max(1,xx.max()-xx.min())
    y=(y-yy.min())/max(1,yy.max()-yy.min())
    result=[]
    for t in templates:
        if view not in t["views"]:continue
        a,b,c,d=t["views"][view]
        if not 0<=a<c<=1 or not 0<=b<d<=1:raise ValueError("invalid template region")
        roi=fg&(x>=a)&(x<=c)&(y>=b)&(y<=d)
        if "rgb" in t:
            roi &= np.linalg.norm(rgb-np.asarray(t["rgb"]),axis=2)<=t.get("color_tolerance",45)
        labels,n=ndi.label(roi)
        if not n:continue
        counts=np.bincount(labels.ravel());counts[0]=0
        k=int(counts.argmax())
        if counts[k]<8:continue
        py,px=np.where(labels==k)
        result.append({"part_id":t["id"],"type":t["type"],"view":view,"bbox":[float(px.min()/w),float(py.min()/h),float((px.max()+1)/w),float((py.max()+1)/h)],"confidence":0.0,"source":"template","evidence_pixels":int(counts[k]),"review_required":True})
    return result
