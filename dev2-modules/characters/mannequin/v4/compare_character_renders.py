#!/usr/bin/env python3
"""Create honest side-by-side image comparison from a source image and actual GLB render.
Requires Pillow. Never fabricates a similarity percentage or approval.
"""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps

def compare(reference,render,out,metadata=None):
    reference=Path(reference);render=Path(render);out=Path(out)
    if not reference.is_file() or not render.is_file():raise FileNotFoundError("Reference and actual render required")
    with Image.open(reference) as r,Image.open(render) as g:
        r.load();g.load()
        if r.width<64 or r.height<64 or g.width<64 or g.height<64:raise ValueError("Images too small")
        result=Image.new("RGB",(1280,820),(18,23,31));draw=ImageDraw.Draw(result)
        for i,(name,img) in enumerate((("REFERENCE IMAGE",r),("ACTUAL GLB RENDER",g))):
            x=i*640;draw.text((x+20,15),name,fill="white")
            thumb=ImageOps.contain(img.convert("RGB"),(600,710))
            result.paste(thumb,(x+320-thumb.width//2,55+(710-thumb.height)//2))
        draw.text((20,785),"No automated identity or photorealism approval; human QA required.",fill=(250,205,155))
    if out.exists():raise FileExistsError("Do not overwrite existing review")
    out.parent.mkdir(parents=True,exist_ok=True)
    result.save(out)
    audit={"reference_sha256":hashlib.sha256(reference.read_bytes()).hexdigest(),
           "render_sha256":hashlib.sha256(render.read_bytes()).hexdigest(),
           "comparison":str(out),"actual_glb_render_supplied":True,
           "approved":False,"placementAllowed":False,"publicationAllowed":False,
           "review":{"human_reviewed":False,"similarity_score":None}}
    if metadata:audit["metadata"]=metadata
    out.with_suffix(".json").write_text(json.dumps(audit,indent=2)+"\n")
    return audit

def main():
    p=argparse.ArgumentParser();p.add_argument("--reference",required=True);p.add_argument("--render",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();print(json.dumps(compare(a.reference,a.render,a.out),indent=2))
if __name__=="__main__":main()
