#!/usr/bin/env python3
"""Image-only front reference intake for V4. Internal JSON is generated automatically.
Usage: python intake_front_image.py input.webp --output build/reference
No user-supplied JSON is accepted. A frontal face must be present for fitting.
"""
import argparse, hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageOps

SUPPORTED={".png",".jpg",".jpeg",".webp",".bmp",".tif",".tiff"}
def intake(source,output):
    source=Path(source)
    if not source.is_file(): raise FileNotFoundError(source)
    if source.suffix.lower() not in SUPPORTED: raise ValueError("Unsupported image format")
    raw=source.read_bytes()
    if len(raw)>40*1024*1024: raise ValueError("Image exceeds 40 MiB")
    with Image.open(source) as im:
        im=ImageOps.exif_transpose(im)
        if im.width<256 or im.height<256: raise ValueError("Image must be at least 256x256")
        if im.width*im.height>40_000_000: raise ValueError("Image too large")
        im=im.convert("RGB")
        output=Path(output);output.mkdir(parents=True,exist_ok=True)
        dst=output/"reference_front.png"
        im.save(dst,optimize=True)
        info={"schema":"silver-reign.v4.front-image-intake.v1",
              "reference_image":str(dst.resolve()),"source_sha256":hashlib.sha256(raw).hexdigest(),
              "width":im.width,"height":im.height,"status":"landmark_detection_required",
              "face_detected":False,"front_alignment_verified":False,
              "hair_excluded_from_face_score":True,"approval":False,
              "target_front_projection_similarity":0.95,
              "note":"This intake does not claim face detection, geometric matching or 95% fit."}
        (output/"reference.internal.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf-8")
        return info
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("image");p.add_argument("--output",default="build/v4-reference")
    a=p.parse_args()
    try: print(json.dumps(intake(a.image,a.output),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as e: print(str(e),file=sys.stderr);sys.exit(2)
