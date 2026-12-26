"""Compact human-review package from existing unapproved scan results."""
import argparse
import json
import struct
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

def build(root, output, asset):
    preview = root / "scan-preview"
    source = json.loads((root / "scan-source/source-evidence.json").read_text())
    review = json.loads((preview / "review.json").read_text())
    metrics = json.loads((preview / "lod-metrics.json").read_text())
    if source["asset"] != asset or review.get("lodGenerated") is not True:
        raise ValueError("INCOMPLETE_OR_WRONG_ASSET")
    for data in (source, review, metrics):
        if data.get("approved") is not False or data.get("placementAllowed") is not False:
            raise ValueError("NOT_UNAPPROVED")
    lods = sorted(metrics["lods"], key=lambda m:m["level"])
    if [m["level"] for m in lods] != [0,1,2]:
        raise ValueError("INCOMPLETE_LODS")
    for m in lods:
        target=preview/f"lod{m['level']}.glb"
        with target.open("rb") as stream:
            magic,version,length=struct.unpack("<4sII",stream.read(12))
        if magic!=b"glTF" or version!=2 or length!=target.stat().st_size or length!=m["bytes"]:
            raise ValueError("INVALID_GLB: "+target.name)
    output.mkdir(parents=True, exist_ok=True)
    names = ["near.png", "mid.png", "far.png"]
    names += [f"lod{level}-{view}.png" for level in range(3) for view in ("near","rear","terrain-front")]
    tile_w, tile_h = 384, 308
    sheet = Image.new("RGB", (tile_w*3, tile_h*4+38), "#22272d")
    draw = ImageDraw.Draw(sheet)
    draw.text((12,12), asset + " | UNAPPROVED | no placement", fill="white")
    for i, name in enumerate(names):
        x, y = (i%3)*tile_w, (i//3)*tile_h+38
        with Image.open(preview/name) as im:
            im.load()
            thumb = ImageOps.contain(im.convert("RGB"), (tile_w-8,tile_h-24))
            sheet.paste(thumb,(x+(tile_w-thumb.width)//2,y+2))
        draw.text((x+6,y+tile_h-20),name,fill="white")
    sheet.save(output/"review.jpg", quality=90, optimize=True)
    parts = json.loads((preview/"source-parts.json").read_text())["parts"]
    individual = preview/"individual-candidates"
    part_sheets = []
    if individual.is_dir():
        for n in range(len(parts)):
            page = Image.new("RGB",(tile_w*2,tile_h*4+38),"#22272d")
            d = ImageDraw.Draw(page)
            d.text((12,12),asset+f" | part {n} | UNAPPROVED",fill="white")
            for row,suffix in enumerate(("","-lod0","-lod1","-lod2")):
                for col,view in enumerate(("front","rear")):
                    name=f"part-{n:03d}{suffix}-{view}.png"
                    with Image.open(individual/name) as im:
                        im.load()
                        thumb=ImageOps.contain(im.convert("RGB"),(tile_w-8,tile_h-24))
                        page.paste(thumb,(col*tile_w+(tile_w-thumb.width)//2,38+row*tile_h+2))
                    d.text((col*tile_w+6,38+(row+1)*tile_h-20),name,fill="white")
            filename=f"part-{n:03d}.jpg"
            page.save(output/filename,quality=88,optimize=True)
            part_sheets.append(filename)
    record = {"asset":asset,"source":source["source"],"lods":lods,
              "meshCount":review["meshCount"],"partCount":len(parts),
              "individualReviewSheets":part_sheets,"visualReview":"pending",
              "approved":False,"placementAllowed":False,
              "devicePerformanceVerified":False}
    (output/"review-summary.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--asset",required=True)
    a=p.parse_args()
    build(a.root,a.output,a.asset)
