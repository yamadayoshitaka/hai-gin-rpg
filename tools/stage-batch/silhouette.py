"""Six orthographic alpha masks, aligned to a common measured bounding box.
Outputs a conservative voxel hull; diagonal views require camera calibration.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
def mask(path,size):
    with Image.open(path) as im:
        if "A" not in im.getbands(): raise ValueError(f"{path}: transparent silhouette required")
        a=np.asarray(im.getchannel("A").resize(size,Image.Resampling.NEAREST))>127
        if not a.any() or a.all(): raise ValueError(f"{path}: invalid foreground mask")
        return a
def hull(src,n):
    # x right, y back, z up. Images use top-left origin.
    f=mask(src/"front.png",(n,n))[::-1,:]
    b=mask(src/"rear.png",(n,n))[::-1,::-1]
    l=mask(src/"left.png",(n,n))[::-1,::-1]
    r=mask(src/"right.png",(n,n))[::-1,:]
    t=mask(src/"top.png",(n,n))[::-1,:]
    d=mask(src/"bottom.png",(n,n))[:,:]
    v=(f.T[:,None,:]&b.T[:,None,:]&l.T[None,:,:]&r.T[None,:,:]&t.T[:,:,None]&d.T[:,:,None])
    if not v.any(): raise ValueError("Empty intersection; check camera alignment")
    return v
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path);p.add_argument("--resolution",type=int,default=128);a=p.parse_args()
    if not 16<=a.resolution<=256: raise ValueError("resolution must be 16..256")
    calibration=json.loads((a.source/"calibration.json").read_text())
    if calibration.get("aligned_orthographic") is not True: raise ValueError("calibrated views required")
    dims=calibration["dimensions"]
    if len(dims)!=3 or min(dims)<=0: raise ValueError("invalid dimensions")
    v=hull(a.source,a.resolution);a.output.mkdir(parents=True,exist_ok=True)
    np.save(a.output/"hull.npy",v)
    (a.output/"hull.json").write_text(json.dumps({"dimensions":dims,"resolution":a.resolution,"occupied":int(v.sum()),"status":"prototype_six_view_only"}))
if __name__=="__main__":main()
