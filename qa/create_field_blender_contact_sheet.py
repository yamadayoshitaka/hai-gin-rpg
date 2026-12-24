#!/usr/bin/env python3
"""Make a review contact sheet from Blender-rendered PNGs; no approval or publishing."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageStat
p=argparse.ArgumentParser()
p.add_argument("root")
a=p.parse_args()
root=Path(a.root)
data=json.loads((root/"render-manifest.json").read_text())
assert data["approved"] is False
names=["broadleaf_tree","conifer_tree","shrub","boulder","fallen_log"]
lods=["near","mid","far"]
lookup={(x["name"],x["lod"]):x for x in data["images"]}
assert len(lookup)==15
cell=300
sheet=Image.new("RGB",(cell*3,cell*5),(236,239,235))
draw=ImageDraw.Draw(sheet)
for row,name in enumerate(names):
 for col,lod in enumerate(lods):
  entry=lookup[(name,lod)]
  with Image.open(root/entry["file"]) as source:
   assert source.size==(640,640)
   thumb=source.convert("RGB")
   stats=ImageStat.Stat(thumb.resize((64,64)))
   assert max(stats.stddev)>5, "blank or near-uniform render: "+entry["file"]
   thumb.thumbnail((280,264))
   sheet.paste(thumb,(col*cell+10,row*cell+27))
  draw.text((col*cell+12,row*cell+7),f"{name} / {lod} / {entry['triangles']} triangles",fill=(15,30,23))
sheet.save(root/"field-blender-contact-sheet.png",optimize=True)
assert (root/"field-blender-contact-sheet.png").stat().st_size>1000
print("PASS: Blender 5x3 contact sheet for manual visual review")
