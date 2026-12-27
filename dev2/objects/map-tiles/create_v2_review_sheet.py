#!/usr/bin/env python3
"""Contact sheets for independent human/vision-model inspection. Never auto-approve."""
import argparse,json,math
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
p=argparse.ArgumentParser()
p.add_argument("--evidence-dir",type=Path,required=True)
p.add_argument("--lane",required=True)
a=p.parse_args()
root=a.evidence_dir
manifest=json.loads((root/"render-evidence-manifest.json").read_text())
assert manifest["lane"]==a.lane and manifest["approved"] is False
items=manifest["results"]
assert items
cols=3
thumb_w,thumb_h=384,288
caption_h=52
rows=math.ceil(len(items)/cols)
sheet=Image.new("RGB",(cols*thumb_w,rows*(thumb_h+caption_h)),(32,34,39))
draw=ImageDraw.Draw(sheet)
for i,item in enumerate(items):
    path=root/item["image"]
    with Image.open(path) as source:
        assert source.format=="PNG" and source.width>=512 and source.height>=384
        frame=ImageOps.contain(source.convert("RGB"),(thumb_w,thumb_h))
    x=(i%cols)*thumb_w
    y=(i//cols)*(thumb_h+caption_h)
    sheet.paste(frame,(x+(thumb_w-frame.width)//2,y))
    draw.text((x+8,y+thumb_h+6),item["candidateId"],fill=(240,240,240))
    draw.text((x+8,y+thumb_h+27),"UNAPPROVED / VISUAL REVIEW PENDING",fill=(255,200,130))
out=root/("review-contact-sheet-"+a.lane+".png")
sheet.save(out,optimize=True)
assert out.stat().st_size>1000
print("REVIEW_SHEET",a.lane,len(items),out)
