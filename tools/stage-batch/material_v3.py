from pathlib import Path
from PIL import Image
import numpy as np, zipfile, io, json
keys="stone wood metal floor roof soil leaf gravel fabric".split()
root=Path("assets/stage-source/materials");root.mkdir(parents=True,exist_ok=True)
rows=[]
with zipfile.ZipFile("assets/stage-source/sheets/stage-material-source-v3.zip") as z:
    for key in keys:
        with Image.open(io.BytesIO(z.read("candidates/"+key+".png"))) as im:
            native=im.size
            a=np.array(im.convert("RGB").resize((4096,4096),Image.Resampling.LANCZOS),dtype=np.float32)
        for axis in (0,1):
            a=np.swapaxes(a,0,axis)
            for i in range(128):
                t=.5*(1-i/128)**2
                l=a[i].copy();r=a[-1-i].copy()
                a[i]=l*(1-t)+r*t;a[-1-i]=r*(1-t)+l*t
            a=np.swapaxes(a,0,axis)
        Image.fromarray(np.clip(a,0,255).astype("uint8")).save(root/(key+".png"))
        rows.append(dict(material=key,native=native,output=[4096,4096],method="Lanczos and edge blend",status="review_only"))
Path("stage-output/material-v3-audit.json").write_text(json.dumps(rows,indent=2))

# V4 design reference and segmented material candidates.
with zipfile.ZipFile("assets/stage-source/sheets/stage-design-source-v4.zip") as z:
    ref=Path("stage-output/design-v4");ref.mkdir(parents=True,exist_ok=True)
    (ref/"design.png").write_bytes(z.read("design.png"))
    (ref/"manifest.json").write_bytes(z.read("manifest.json"))
    for key in "stone wood roof plaster banner fabric stained_glass".split():
        with Image.open(io.BytesIO(z.read("candidates/"+key+".png"))) as im:
            native=im.size
            im.convert("RGB").resize((4096,4096),Image.Resampling.LANCZOS).save(root/(key+".png"))
        rows.append(dict(material=key,native=native,output=[4096,4096],source="v4",status="review_only"))
(ref/"material-audit.json").write_text(json.dumps(rows,indent=2))
