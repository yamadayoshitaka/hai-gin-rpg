"""Create 2048 long-side source working images; preserve native measurements."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageOps
def prepare(o):
    out=o/"highres";out.mkdir(exist_ok=True)
    records={}
    for p in sorted((o/"native").glob("*.png")):
        with Image.open(p) as src:
            src=src.convert("RGB")
            # Minimum side >=1024 and long side >=2048, no aspect distortion.
            scale=max(1024/min(src.size),2048/max(src.size))
            size=tuple(round(x*scale) for x in src.size)
            dest=out/p.name
            src.resize(size,Image.Resampling.LANCZOS).save(dest)
            records[p.stem]={"native":list(src.size),"output":list(size),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    if len(records)!=34:raise ValueError("expected 34 source crops")
    result={"count":len(records),"min_output_side":min(min(x["output"]) for x in records.values()),"native_detail_added":False,"working_images_only":True,"cells":records}
    (o/"high_resolution.json").write_text(json.dumps(result,indent=2))
    return result
