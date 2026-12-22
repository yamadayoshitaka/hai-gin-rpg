"""Diagnostic silhouette extraction; no inferred facial landmark approval."""
import numpy as np
from PIL import Image
import json,sys
from pathlib import Path

def measure(path):
    im=np.asarray(Image.open(path).convert("RGBA"),dtype=float)
    h,w=im.shape[:2]
    rgb=im[:,:,:3]
    edge=np.concatenate((rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]))
    bg=np.median(edge,axis=0)
    noise=float(np.percentile(np.linalg.norm(edge-bg,axis=1),90))
    alpha=im[:,:,3]
    if np.any(alpha<10):
        mask=alpha>128
        method="alpha"
    elif noise<=25:
        mask=np.linalg.norm(rgb-bg,axis=2)>max(30,noise*2)
        method="uniform-background"
    else:
        return dict(status="background-ambiguous",borderNoise=noise,reviewRequired=True)
    ys,xs=np.where(mask)
    if not len(xs) or len(xs)/(h*w)>.85:
        return dict(status="invalid-mask",reviewRequired=True)
    x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())
    rows=[]
    for t in np.linspace(0,1,101):
        y=round(y0+t*(y1-y0))
        xx=np.flatnonzero(mask[y])
        if len(xx): rows.append(dict(heightFraction=float(t),leftPx=int(xx.min()),rightPx=int(xx.max()),widthPx=int(xx.max()-xx.min()+1)))
    return dict(status="diagnostic",method=method,imageSize=[w,h],boxPx=[x0,y0,x1,y1],rows=rows,borderNoise=noise,reviewRequired=True,approved=False)

if __name__=="__main__":
    src,out=map(Path,sys.argv[1:])
    results={p.name:measure(p) for p in sorted(src.glob("*.png"))}
    out.write_text(json.dumps(results,indent=2))
    print({k:v["status"] for k,v in results.items()})
