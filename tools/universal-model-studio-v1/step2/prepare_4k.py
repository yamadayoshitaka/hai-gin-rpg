"""CPU-only reference preparation; never overwrite source or claim recovered detail."""
import argparse, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import gaussian_filter
from reconstruct import foreground

def prepare(source, out, strength=0.35):
    im=ImageOps.exif_transpose(Image.open(source)).convert("RGBA")
    rgba=np.asarray(im)
    mask,method=foreground(rgba)
    if mask.shape != rgba.shape[:2] or not mask.any():
        raise ValueError("invalid foreground")
    rgb=rgba[:,:,:3].astype(np.float32)/255
    lum=rgb @ np.array([.2126,.7152,.0722])
    sigma=max(3,min(mask.shape)/20)
    weight=gaussian_filter(mask.astype(float),sigma)
    low=gaussian_filter(lum*mask,sigma)/np.maximum(weight,1e-6)
    ref=float(np.median(low[mask]))
    gain=np.clip((ref/np.maximum(low,.05))**strength,.8,1.25)
    corrected=np.clip(rgb*gain[:,:,None],0,1)
    result=np.dstack((np.round(corrected*255).astype(np.uint8),mask.astype(np.uint8)*255))
    scale=4096/max(im.size)
    size=tuple(max(1,round(v*scale)) for v in im.size)
    Image.fromarray(result).resize(size,Image.Resampling.LANCZOS).save(out)
    return {"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"native_size":list(im.size),"output_size":list(size),"foreground_method":method,"foreground_fraction":float(mask.mean()),"illumination_strength":strength,"shadow_free_verified":False,"new_detail_recovered":False,"review_required":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--strength",type=float,default=.35)
    a=p.parse_args()
    if not 0<=a.strength<=1: p.error("strength must be 0..1")
    a.output.mkdir(parents=True,exist_ok=False)
    report={}
    for view in ("front","right","back","left"):
        report[view]=prepare(a.source/(view+".png"),a.output/(view+".png"),a.strength)
    (a.output/"preprocessing.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__": main()
