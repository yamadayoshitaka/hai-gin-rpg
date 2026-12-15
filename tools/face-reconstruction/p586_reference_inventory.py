import json,sys,hashlib
from pathlib import Path
from PIL import Image
from p586_compare import VIEWS
root=Path("assets/face-jobs/lucia")
work=Path("work/p586/input")
out=Path("work/p586/output")
files=[]
for p in sorted(root.rglob("*")):
    if p.suffix.lower() not in (".png",".jpg",".jpeg",".webp"): continue
    try:
        with Image.open(p) as im: size=list(im.size)
        files.append({"path":str(p),"native_size":size})
    except OSError: continue
missing=[]
for v in VIEWS:
    p=work/"reference"/(v+".png")
    try:
        with Image.open(p) as im:
            if im.size!=(4096,4096) or im.convert("L").getextrema()[1]<=127: missing.append(v)
    except OSError: missing.append(v)
cal=(work/"calibration.json").is_file()
landmarks=(work/"landmarks.json").is_file()
result={"registered_images":files,"missing_or_invalid_masks":missing,"calibration_present":cal,"landmarks_present":landmarks,"color_reference_present":(work/"color_gains.json").is_file(),"policy":"Do not synthesize missing views from the baseline or reinterpret uncalibrated images as ground truth; native detail is independent of 4K resampling."}
(out/"reference_inventory.json").write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!="registered_images"}))
if missing or not cal: raise SystemExit("Missing independently calibrated reference masks")
