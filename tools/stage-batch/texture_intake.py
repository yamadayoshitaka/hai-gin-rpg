from pathlib import Path
from PIL import Image
import numpy as np,json
root=Path("assets/stage-source/materials")
out=Path("stage-output/texture-intake")
out.mkdir(parents=True,exist_ok=True)
rows=[]
for key in ("stone","wood","metal","leaf","roof","floor","soil","gravel","fabric","plaster","banner","stained_glass"):
    p=root/(key+".png")
    row={"material":key,"status":"missing","required_size":[4096,4096]}
    if p.exists():
        with Image.open(p) as im:
            a=np.asarray(im.convert("RGB"),dtype=np.float32)
            row["size"]=list(im.size)
            dx=np.abs(np.diff(a,axis=1)).mean()
            dy=np.abs(np.diff(a,axis=0)).mean()
            row["mean_adjacent_difference"]=float((dx+dy)/2)
            row["status"]="candidate" if min(im.size)>=4096 and min(dx,dy)>.3 else "rejected"
            row["limitations"]="Pixel dimensions and variation alone do not establish native detail; visual approval required."
    rows.append(row)
(out/"audit.json").write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
