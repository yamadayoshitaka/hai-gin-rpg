"""P320 fixed Lucia sheet; no other image inputs."""
from pathlib import Path
import hashlib, json, sys
from PIL import Image, ImageOps, ImageDraw

SRC = Path("assets/face-jobs/lucia/lucia_sheet.png")
OUT = Path("work/p320")
OUT.mkdir(parents=True, exist_ok=True)
AUDIT = OUT / "audit.json"
a = {"experiment":"P320", "input":str(SRC), "quality_pass":False,
     "review_only":True, "status":"failure", "stages":{}, "cells":{}}
def save():
    AUDIT.write_text(json.dumps(a, indent=2), encoding="utf-8")
def stage(name):
    a["stages"][name] = "done"
    save()
save()
if not SRC.is_file():
    a["error"] = "missing required lucia_sheet.png"
    save()
    sys.exit(1)
try:
    im = Image.open(SRC).convert("RGB")
    if im.size != (1536,1024):
        raise ValueError("P320 fixed sheet layout requires 1536x1024; no guessed crops")
    a["source_sha256"] = hashlib.sha256(SRC.read_bytes()).hexdigest()
    a["source_size"] = list(im.size)
    stage("input")
    cells = {"identity": (0,0,377,548)}
    names = ["front","left45","left90","back","right90","right45"]
    for prefix,edges,y0,y1 in [
        ("hair",[378,567,761,958,1150,1346,1536],34,270),
        ("bald",[379,506,623,736,850,963,1073],340,494)]:
        for i,n in enumerate(names):
            cells[prefix+"_"+n] = (edges[i]+2,y0,edges[i+1]-2,y1)
    for i,n in enumerate(["joy","anger","sadness","fun","surprise","confusion","shy","resolve"]):
        edges=[1076,1190,1307,1424,1536]
        y0,y1=(340,483) if i<4 else (514,659)
        j=i%4
        cells["expr_"+n]=(edges[j]+2,y0,edges[j+1]-2,y1)
    edges=[379,526,660,798,932,1073]
    for i,n in enumerate("AIUEO"):
        cells["viseme_"+n]=(edges[i]+2,565,edges[i+1]-2,689)
    edges=[4,121,232,339,440]
    for i,n in enumerate(["eye","eyelid","ear","nose","lips","mouth","braid","ornament"]):
        j=i%4
        y0,y1=(763,864) if i<4 else (895,988)
        cells["detail_"+n]=(edges[j]+2,y0,edges[j+1]-2,y1)
    split=OUT/"split"; native=OUT/"native"
    split.mkdir(exist_ok=True); native.mkdir(exist_ok=True)
    sheet=Image.new("RGB",(6*180,6*200),(30,30,30)); d=ImageDraw.Draw(sheet)
    for i,(name,box) in enumerate(cells.items()):
        crop=im.crop(box)
        crop.save(native/(name+".png"))
        # Letterbox, never stretch; 1024 is resampled, not native detail.
        scaled=ImageOps.pad(crop,(1024,1024),method=Image.Resampling.LANCZOS,color=(63,63,65))
        scaled.save(split/(name+".png"))
        info={"box":list(box),"native_size":list(crop.size),"output_size":[1024,1024],
              "native_under_512":min(crop.size)<512}
        if name.startswith("bald_"):
            # Skin-colored silhouette from native pixels, avoiding label regions.
            p=crop.load(); rows=[]
            for y in range(crop.height):
                xs=[x for x in range(crop.width) if p[x,y][0]-p[x,y][2]>16 and p[x,y][0]>90 and p[x,y][0]-p[x,y][1]>4]
                rows.append([min(xs),max(xs)] if len(xs)>=3 else None)
            valid=[i for i,r in enumerate(rows) if r is not None]
            if len(valid)<crop.height*.65:
                raise ValueError("insufficient silhouette: "+name)
            info["silhouette_rows"]=rows
            info["silhouette_y"]=[min(valid),max(valid)]
        a["cells"][name]=info
        x=(i%6)*180; y=(i//6)*200
        sheet.paste(ImageOps.contain(crop,(172,172)),(x+4,y+4))
        d.text((x+4,y+177),name,fill="white")
    a["review_only"]=any(c["native_under_512"] for c in a["cells"].values())
    a["native_resolution_note"]="1024px resampling does not restore native detail"
    sheet.save(OUT/"split_review.jpg",quality=92)
    stage("split")
except Exception as exc:
    a["error"]=str(exc); save(); raise
