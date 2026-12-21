"""Conservative reference preprocessing; no semantic recognition or absolute scale inference."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
VIEWS=("front","right","back","left")
def analyze(path, out):
    with Image.open(path) as source:
        if source.width*source.height>64000000: raise ValueError("image too large")
        image=ImageOps.exif_transpose(source).convert("RGBA")
    w,h=image.size
    if min(w,h)<32: raise ValueError("image too small")
    a=np.asarray(image)
    alpha=a[:,:,3]
    if np.any(alpha<255):
        if not np.any(alpha>=128): raise ValueError("transparent image has no foreground above alpha threshold")
        mask=alpha>=128; method="alpha"; confidence="observed_alpha"
    else:
        rgb=a[:,:,:3].astype(np.float32)
        border=np.concatenate((rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]))
        bg=np.median(border,axis=0)
        spread=np.linalg.norm(border-bg,axis=1)
        threshold=max(24,float(np.percentile(spread,95))+12)
        mask=np.linalg.norm(rgb-bg,axis=2)>threshold
        method="border_color"; confidence="unverified_candidate"
    yy,xx=np.where(mask)
    if len(xx)==0 or len(xx)==w*h: raise ValueError("foreground cannot be isolated")
    box=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]
    Image.fromarray(mask.astype(np.uint8)*255).save(out)
    return {"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"native_size":[w,h],"bbox_px":box,"width_px":box[2]-box[0],"height_px":box[3]-box[1],"foreground_fraction":float(mask.mean()),"method":method,"alpha_threshold":128 if method=="alpha" else None,"transparent_fraction":float((alpha<255).mean()),"confidence":confidence,"mask":out.name}
def main():
    p=argparse.ArgumentParser()
    for view in VIEWS:p.add_argument("--"+view,type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    result={"status":"candidate","units":"pixels","absolute_scale":None,"semantic_parts":None,"views":{}}
    for view in VIEWS:result["views"][view]=analyze(getattr(args,view),args.output/(view+"_mask.png"))
    (args.output/"measurements.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
if __name__=="__main__":main()
