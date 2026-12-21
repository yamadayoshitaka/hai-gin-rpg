"""REG-02 candidate image analysis; explicit composite regions, no invented scale."""
import argparse, hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools/universal-model-studio-v1"))
from preprocess import analyze, VIEWS

def run(request, regions, output, repo=REPO):
    if request["mode"] != "candidate":
        raise ValueError("candidate mode required")
    output = Path(output).resolve()
    # Never write into registered or approved asset directories.
    work = (repo / "work/registration").resolve()
    if work not in output.parents:
        raise ValueError("output must be under work/registration")
    output.mkdir(parents=True, exist_ok=False)
    result = {"status":"candidate", "objectId":request["objectId"],
              "units":"pixels", "absolute_scale":None, "semantic_parts":None,
              "views":{}, "warnings":[]}
    for entry in request["inputs"]:
        if entry["role"] != "reference":
            continue
        meta = entry["image"]
        module = (repo / "dev2-modules/objects").resolve()
        path = (module / entry["path"]).resolve()
        if module not in path.parents:
            raise ValueError("source outside repository")
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("reference hash mismatch")
        with Image.open(path) as src:
            if src.width * src.height > 64000000:
                raise ValueError("image too large")
            image = ImageOps.exif_transpose(src).convert("RGBA")
        if image.size != (meta["widthPx"],meta["heightPx"]):
            raise ValueError("image dimensions mismatch")
        if meta["view"] == "composite":
            crops = regions.get(meta["imageId"], {})
            if not crops:
                result["warnings"].append("Composite regions required: "+meta["imageId"])
            if not set(crops).issubset(meta["views"]):
                raise ValueError("undeclared composite view")
        else:
            crops = {meta["view"]:[0,0,*image.size]}
        for view, box in crops.items():
            if view not in VIEWS:
                continue
            if view in result["views"]:
                raise ValueError("duplicate primary view")
            if len(box)!=4 or any(type(v) is not int for v in box):
                raise ValueError("integer crop coordinates required")
            x0,y0,x1,y1=box
            if not (0<=x0<x1<=image.width and 0<=y0<y1<=image.height):
                raise ValueError("crop outside source")
            crop = output / (view+"_crop.png")
            image.crop(box).save(crop)
            row = analyze(crop, output / (view+"_mask.png"))
            row.update(sourceImageId=meta["imageId"],sourceSha256=entry["sha256"],
                       sourceRegionPx=box,projection=meta["projection"],
                       provenance=meta["provenance"],review_required=True)
            result["views"][view]=row
    missing = sorted(set(VIEWS)-set(result["views"]))
    if missing:
        result["warnings"].append("Missing views: "+", ".join(missing))
    result["measurement_ready"] = not missing and all(
        v["projection"]=="orthographic" for v in result["views"].values())
    (output/"measurements.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("request",type=Path)
    p.add_argument("regions",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    r=run(json.loads(a.request.read_text()),json.loads(a.regions.read_text()),a.output)
    print(json.dumps(r,indent=2))
    if not r["measurement_ready"]:
        sys.exit(2)
