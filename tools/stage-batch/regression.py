"""Orthographic projection matrices map normalized voxel coordinates to image UV.
Each camera must be calibrated independently; no inferred diagonal cameras."""
import json,argparse
from pathlib import Path
import numpy as np
from PIL import Image
VIEWS="front rear left right top bottom front_left front_right rear_left rear_right".split()
def run(src,out,n):
    cal=json.loads((src/"calibration.json").read_text())
    dims=np.asarray(cal["dimensions"],dtype=float)
    if dims.shape!=(3,) or not np.isfinite(dims).all() or (dims<=0).any(): raise ValueError("Invalid dimensions")
    axis=(np.arange(n)+.5)/n
    points=np.stack(np.meshgrid(axis,axis,axis,indexing="ij"),axis=-1).reshape(-1,3)
    occupied=np.ones(len(points),dtype=bool)
    views=[]
    for name in VIEWS:
        matrix=np.asarray(cal["projections"][name],dtype=float)
        if matrix.shape!=(2,4) or not np.isfinite(matrix).all() or np.linalg.matrix_rank(matrix[:,:3])!=2: raise ValueError(name+": invalid projection")
        with Image.open(src/(name+".png")) as im:
            if "A" not in im.getbands(): raise ValueError(name+": alpha required")
            mask=np.asarray(im.getchannel("A").resize((n,n),Image.Resampling.NEAREST))>127
        if not mask.any() or mask.all(): raise ValueError(name+": invalid mask")
        uv=points@matrix[:,:3].T+matrix[:,3]
        xy=np.floor(uv*n).astype(int)
        valid=((xy>=0)&(xy<n)).all(axis=1)
        x,y=np.clip(xy,0,n-1).T
        occupied &= valid & mask[y,x]
        views.append((name,mask,x,y,valid))
    if not occupied.any(): raise ValueError("Empty hull")
    out.mkdir(parents=True,exist_ok=True)
    scores=[]
    for name,mask,x,y,valid in views:
        pred=np.zeros_like(mask);sel=occupied&valid;pred[y[sel],x[sel]]=True
        iou=float((pred&mask).sum()/(pred|mask).sum())
        diff=np.zeros((*mask.shape,3),dtype=np.uint8)
        diff[pred&mask]=(180,180,180);diff[mask&~pred]=(255,60,60);diff[pred&~mask]=(60,120,255)
        Image.fromarray(diff).save(out/(name+"-difference.png"))
        scores.append({"view":name,"iou":iou})
    np.save(out/"hull.npy",occupied.reshape((n,n,n)))
    (out/"hull.json").write_text(json.dumps({"dimensions":dims.tolist(),"resolution":n,"status":"review_only","scores":scores,"minimum_iou":min(s["iou"] for s in scores)},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path);p.add_argument("--resolution",type=int,default=96);a=p.parse_args()
    if not 16<=a.resolution<=192: raise ValueError("resolution must be 16..192")
    run(a.source,a.output,a.resolution)
