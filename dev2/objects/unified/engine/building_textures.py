"""Extract source-relative material swatches; tile via mirrored crop, not a recovered PBR texture."""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image,ImageOps
p=argparse.ArgumentParser();p.add_argument("request",type=Path);p.add_argument("source",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
q=json.loads(a.request.read_text());assert hashlib.sha256(a.source.read_bytes()).hexdigest()==q["reference"]["sha256"]
im=Image.open(a.source).convert("RGB");a.output.mkdir(parents=True,exist_ok=True);files={}
for mid,box in q["textureCrops"].items():
 x,y,r,b=box;assert 0<=x<r<=im.width and 0<=y<b<=im.height
 tile=im.crop(box).resize((128,128),Image.Resampling.LANCZOS)
 canvas=Image.new("RGB",(512,512))
 for i in range(4):
  for j in range(4):
   t=ImageOps.mirror(tile) if i%2 else tile
   if j%2:t=ImageOps.flip(t)
   canvas.paste(t,(i*128,j*128))
 dest=a.output/(mid+".jpg");canvas.save(dest,quality=84);files[mid]=str(dest.resolve())
q["textureFiles"]=files
(a.output/"resolved.json").write_text(json.dumps(q,indent=2))
