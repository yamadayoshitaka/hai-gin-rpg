"""Independent image segmentation and silhouette measurement."""
import cv2
import numpy as np
from pathlib import Path

def extract(rgb, tolerance=18, min_area=32):
    """Estimate border background in Lab; preserve enclosed holes and fine foreground."""
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
    border=np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])
    bg=np.median(border,axis=0)
    distance=np.linalg.norm(lab-bg,axis=2)
    candidate=(distance>tolerance).astype(np.uint8)
    count, labels, stats, _=cv2.connectedComponentsWithStats(candidate,8)
    mask=np.zeros(candidate.shape,np.uint8)
    removed=0
    for i in range(1,count):
        area=int(stats[i,cv2.CC_STAT_AREA])
        if area>=min_area:
            mask[labels==i]=255
        else:
            removed+=area
    if not mask.any():
        raise ValueError("Empty foreground")
    fraction=float(np.mean(mask>0))
    if not .01<fraction<.95:
        raise ValueError("Unreliable foreground coverage")
    return mask, {"background_lab":bg.tolist(),"foreground_fraction":fraction,"removed_pixels":removed,
                  "border_deviation":float(np.median(np.linalg.norm(border-bg,axis=1)))}

def measure(mask):
    y,x=np.nonzero(mask)
    if not len(x):
        raise ValueError("Empty mask")
    rows=[]
    for row in range(int(y.min()),int(y.max())+1):
        xs=np.flatnonzero(mask[row])
        if len(xs):
            runs=np.split(xs,np.flatnonzero(np.diff(xs)>1)+1)
            rows.append({"y":row,"runs":[[int(r[0]),int(r[-1])] for r in runs]})
    return {"bbox":[int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1],
            "area":int(len(x)),"centroid":[float(x.mean()),float(y.mean())],"rows":rows}

def diagnostics(rgb, mask, out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    contour,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    overlay=rgb.copy()
    cv2.drawContours(overlay,contour,-1,(255,40,40),2)
    isolated=np.where(mask[:,:,None]>0,rgb,255).astype(np.uint8)
    for name,img in (("original",rgb),("overlay",overlay),("cutout",isolated)):
        if not cv2.imwrite(str(out/(name+".jpg")),cv2.cvtColor(img,cv2.COLOR_RGB2BGR)):
            raise IOError("Cannot write "+name)
    if not cv2.imwrite(str(out/"mask.png"),mask):
        raise IOError("Cannot write mask")

def head_silhouette(rgb):
    # Separate chromatic skin from neutral background, including shaded skin.
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
    h,w=lab.shape[:2]
    border=np.concatenate([lab[:max(1,h//100)].reshape(-1,3),lab[:,:max(1,w//100)].reshape(-1,3),lab[:,-max(1,w//100):].reshape(-1,3)])
    bg=np.median(border,axis=0)
    chroma=np.linalg.norm(lab[:,:,1:]-bg[1:],axis=2)
    noise=float(np.percentile(np.linalg.norm(border[:,1:]-bg[1:],axis=1),75))
    threshold=max(3.,min(9.,noise+2.))
    seed=(chroma>threshold).astype(np.uint8)*255
    k=max(3,int(max(h,w)*.004)|1)
    seed=cv2.morphologyEx(seed,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    contours,_=cv2.findContours(seed,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    if not contours: raise ValueError("No chromatic head outline")
    mask=np.zeros_like(seed)
    cv2.drawContours(mask,[max(contours,key=cv2.contourArea)],-1,255,cv2.FILLED)
    fraction=float(np.mean(mask>0))
    if not .12<fraction<.95: raise ValueError("Unreliable head silhouette coverage")
    y,x=np.nonzero(mask)
    if (y.max()-y.min())<.55*h or (x.max()-x.min())<.25*w:
        raise ValueError("Incomplete head silhouette extent")
    return mask,{"foreground_fraction":fraction,"method":"chromatic external contour","chroma_threshold":threshold,"background_lab":bg.tolist()}

def process(rgb,out,head_outline=False):
    mask,audit=head_silhouette(rgb) if head_outline else extract(rgb)
    audit.update(measure(mask))
    diagnostics(rgb,mask,out)
    return mask,audit
