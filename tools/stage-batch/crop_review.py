import json, zipfile, io
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
root=Path("assets/stage-source/sheets")
out=Path("stage-output/crop-review")
out.mkdir(parents=True,exist_ok=True)
m=json.loads((root/"manifest.json").read_text())
audit=[]
thumbs=[]
with zipfile.ZipFile(root/m["archive"]["file"]) as z:
    sheets={}
    for s in m["sheets"]:
        matches=[n for n in z.namelist() if Path(n).name==s["file"]]
        if len(matches)!=1: raise ValueError("Ambiguous or missing sheet "+s["file"])
        with Image.open(io.BytesIO(z.read(matches[0]))) as im:
            sheets[s["id"]]=im.convert("RGB")
    for c in m["crops"]:
        im=sheets[c["sheet"]]
        x,y,X,Y=c["box"]
        if not (0<=x<X<=im.width and 0<=y<Y<=im.height):
            raise ValueError("Invalid crop "+c["id"])
        crop=im.crop((x,y,X,Y))
        crop.save(out/(c["id"]+"-native.png"))
        scale=4096/max(crop.size)
        crop.resize(tuple(round(v*scale) for v in crop.size),Image.Resampling.LANCZOS).save(out/(c["id"]+"-4k-reference.jpg"),quality=94)
        thumbs.append((c["id"],ImageOps.contain(crop,(240,160))))
        audit.append(dict(id=c["id"],native_size=crop.size,native_gate=min(crop.size)>=m["minimumNativeCropDimension"],status="review_only",reason="Candidate bounds and material separation not verified"))
board=Image.new("RGB",(6*250,((len(thumbs)+5)//6)*190),"#eeeeee")
d=ImageDraw.Draw(board)
for i,(name,im) in enumerate(thumbs):
    x=i%6*250;y=i//6*190
    board.paste(im,(x,y));d.text((x+4,y+164),name,fill="black")
board.save(out/"contact-sheet.jpg",quality=94)
(out/"audit.json").write_text(json.dumps(audit,indent=2))
