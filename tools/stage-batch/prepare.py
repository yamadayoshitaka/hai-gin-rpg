"""Prepare approved source images without overwriting originals."""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image,ImageOps,ImageFilter
import numpy as np
from inventory import inventory,ROOT

def prepare(row,source,out):
    src=source/row["id"]; dst=out/row["id"]
    images={}
    for slot in row["required"]:
        p=src/(slot+".png")
        with Image.open(p) as im:
            if im.format!="PNG" or min(im.size)<512: raise ValueError(f"{p}: invalid native source")
            im.load()
            images[slot]={"size":list(im.size),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    dst.mkdir(parents=True,exist_ok=True)
    for slot in row["required"]:
        with Image.open(src/(slot+".png")) as im:
            im=im.convert("RGBA")
            im.thumbnail((4096,4096),Image.Resampling.LANCZOS)
            scale=4096/max(im.size)
            im=im.resize(tuple(max(1,round(n*scale)) for n in im.size),Image.Resampling.LANCZOS)
            im.save(dst/(slot+".png"))
    # Height is an authored input, not inferred from color or baked shadows.
    with Image.open(dst/"height.png") as im:
        h=np.asarray(im.convert("L"),dtype=np.float32)/255
    gy,gx=np.gradient(h)
    n=np.stack((-gx,gy,np.ones_like(h)),axis=-1)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    Image.fromarray(np.round((n*.5+.5)*255).astype("uint8")).save(dst/"normal.png")
    (dst/"source-manifest.json").write_text(json.dumps({"id":row["id"],"sources":images,"working_max_dimension":4096,"normal":"height-derived candidate; visual review required"},indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument("--target",required=True);p.add_argument("--input",type=Path,default=ROOT/"assets/stage-source");p.add_argument("--output",type=Path,default=ROOT/"stage-output/prepared");a=p.parse_args()
    rows=[r for r in inventory() if a.target in ("all",r["id"])]
    if not rows: raise SystemExit("unknown target")
    failures=[]
    for r in rows:
        try: prepare(r,a.input,a.output)
        except (OSError,ValueError) as e: failures.append({"id":r["id"],"error":str(e)})
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"prepare-audit.json").write_text(json.dumps(failures,ensure_ascii=False,indent=2))
    if failures: raise SystemExit(2)
if __name__=="__main__": main()
