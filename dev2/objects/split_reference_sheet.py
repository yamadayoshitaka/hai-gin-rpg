"""Propose image panels; never infer view labels from position alone."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

def spans(active):
    edges=np.diff(np.r_[False,active,False].astype(int))
    return list(zip(np.where(edges==1)[0],np.where(edges==-1)[0]))

def split(image, output):
    im=ImageOps.exif_transpose(Image.open(image)).convert("RGB")
    a=np.asarray(im,dtype=np.int16)
    border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
    bg=np.median(border,axis=0)
    mask=np.max(np.abs(a-bg),axis=2)>35
    rows=spans(mask.mean(axis=1)>.015)
    panels=[]
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    for y0,y1 in rows:
        if y1-y0<im.height*.08: continue
        for x0,x1 in spans(mask[y0:y1].mean(axis=0)>.015):
            if x1-x0<im.width*.08: continue
            box=list(map(int,(x0,y0,x1,y1)))
            name=f"panel-{len(panels)+1:02}.png"
            im.crop(tuple(box)).save(output/name)
            panels.append({"file":name,"bbox":box,"view":None})
    report={"source":str(image),"panels":panels,"reviewRequired":True,"method":"background projection heuristic"}
    (output/"panels.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("output")
    a=p.parse_args()
    print(json.dumps(split(a.image,a.output),indent=2))
