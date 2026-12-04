"""P243 image-only intake. Format validation and lossless cell extraction only.
Does not certify identity, segmentation, camera calibration or 3D construction.
Dependency: Pillow. Run: python p243_image_intake.py INPUT_DIR OUTPUT_DIR
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops
import tempfile
import re

VIEWS = "front front45 side90 back side270 front315".split()
SPECS = {
    "01_bald": (3, 2, VIEWS),
    "02_hair": (3, 2, VIEWS),
    "03_groom": (3, 2, VIEWS),
    "04_expression": (5, 4, "neutral joy joy_mid joy_strong anger anger_mid anger_strong sad sad_mid sad_strong fun fun_mid fun_strong blink look_left look_right look_up look_down brow_up brow_down".split()),
    "05_viseme": (3, 2, "neutral A I U E O".split()),
    "06_detail": (3, 2, "eyes_front eye_side nose_side lips_closed mouth_open ear_side".split()),
    "07_jaw_neck": (3, 2, "front_neutral front45_neutral side90_neutral side270_neutral underside_neutral side90_open".split()),
    "08_dental_oral": (3, 2, "closed_front slightly_open_front A_front A_side90 upper_arch lower_arch".split()),
    "09_eyelids": (4, 4, "open_front quarter_front half_front closed_front open_front45 quarter_front45 half_front45 closed_front45 open_side90 quarter_side90 half_side90 closed_side90 wink_L_front wink_R_front closed_front315 closed_side270".split()),
    "10_viseme_side": (3, 2, "neutral A I U E O".split()),
}
MIN_CELL = 512
MAX_PIXELS = 100_000_000
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing or invalid PNG: {path}")
    with Image.open(path) as im:
        if im.format != "PNG" or getattr(im, "n_frames", 1) != 1:
            raise ValueError(f"Expected a single PNG: {path}")
        if im.width*im.height > MAX_PIXELS:
            raise ValueError(f"Image too large: {path}")
        im.load()
        return im.convert("RGB")
def intake(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", source.name):
        raise ValueError("Invalid character directory name")
    if source == output or source in output.parents or output in source.parents:
        raise ValueError("Input and output must be independent directories")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Use an empty output directory to avoid stale data")
    manifest = {"character":source.name,"schema":"P243","state":"FORMAT_CHECK_ONLY","material_format_pass":True,"generation_allowed":False,
                "identity_verified":False,"calibration_verified":False,"blender_executed":False,
                "releaseApproved":False,"sources":{},"cells":{},"warnings":[]}
    pending = []
    missing = []
    for group,(_,_,names) in SPECS.items():
        if not (source/(group+".png")).is_file():
            missing.extend(f"{group}/{name}.png" for name in names if not (source/group/(name+".png")).is_file())
    if missing: raise ValueError("MISSING REQUIRED MATERIALS: "+", ".join(missing))
    for group,(cols,rows,names) in SPECS.items():
        sheet, directory = source/(group+".png"), source/group
        if sheet.exists() and directory.exists():
            raise ValueError(f"Ambiguous inputs for {group}: choose sheet or individual PNGs")
        if sheet.exists():
            image=load(sheet)
            w,h=image.size
            if w%cols or h%rows or w//cols != h//rows:
                raise ValueError(f"Invalid grid dimensions: {sheet} {image.size}")
            cell=w//cols
            manifest["sources"][sheet.relative_to(source).as_posix()]=sha(sheet)
            images=[image.crop((i%cols*cell,i//cols*cell,(i%cols+1)*cell,(i//cols+1)*cell)) for i in range(len(names))]
        else:
            images=[]
            for name in names:
                p=directory/(name+".png")
                images.append(load(p))
                manifest["sources"][p.relative_to(source).as_posix()]=sha(p)
        group_hashes=set()
        for name,im in zip(names,images):
            if im.width!=im.height or im.width<MIN_CELL:
                raise ValueError(f"{group}/{name}: expected square {MIN_CELL}px or larger")
            if max(hi-lo for lo,hi in im.getextrema())<12:
                raise ValueError(f"{group}/{name}: empty or nearly uniform image")
            digest=hashlib.sha256(im.tobytes()).hexdigest()
            if digest in group_hashes:
                raise ValueError(f"{group}/{name}: identical cell in same group")
            group_hashes.add(digest)
            if im.width<1024:manifest["warnings"].append(f"{group}/{name}: below preferred 1024px")
            rel=f"{group}/{name}.png"
            manifest["cells"][rel]={"width":im.width,"height":im.height,"rgb_sha256":digest}
            pending.append((rel,im))
    # Nothing written before all mandatory images pass format checks.
    output.mkdir(parents=True,exist_ok=True)
    for rel,im in pending:
        p=output/rel;p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
        manifest["cells"][rel]["png_sha256"]=sha(p)
    (output/"intake.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return manifest
def self_test():
    # Synthetic grid parser test only. Never a production character.
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);source=root/"synthetic-format-test";source.mkdir()
        for group,(cols,rows,names) in SPECS.items():
            im=Image.new("RGB",(cols*MIN_CELL,rows*MIN_CELL),(128,128,128))
            for i,name in enumerate(names):
                tile=Image.new("RGB",(MIN_CELL,MIN_CELL),(128,128,128))
                tile.paste((20+i*10,30,230),(70+i,70,300,400))
                im.paste(tile,(i%cols*MIN_CELL,i//cols*MIN_CELL))
            im.save(source/(group+".png"))
        m=intake(source,root/"out")
        assert len(m["cells"])==84 and not m["releaseApproved"]
        (source/"09_eyelids.png").unlink()
        try:intake(source,root/"reject")
        except ValueError as e:assert "09_eyelids/closed_side90.png" in str(e) and "09_eyelids/half_front.png" in str(e)
        else:raise AssertionError("Missing eyelid sheet was not rejected")
        assert not (root/"reject").exists()
        print("P243 synthetic 84-cell intake and missing-material rejection PASS; no Blender generation performed")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",nargs="?");p.add_argument("output",nargs="?")
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test()
    elif a.source and a.output:
        m=intake(a.source,a.output)
        print(json.dumps({"cells":len(m["cells"]),"state":m["state"]},ensure_ascii=False))
    else:p.error("Specify source and output directories or --self-test")
