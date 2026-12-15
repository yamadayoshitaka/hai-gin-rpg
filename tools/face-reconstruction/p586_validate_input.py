import json,struct,hashlib,sys
from pathlib import Path
from PIL import Image
root=Path(sys.argv[1])
src=root/"lucia_P535_silver_hair.glb"
with src.open("rb") as f:
    magic,version,length=struct.unpack("<4sII",f.read(12))
    if magic!=b"glTF" or version!=2 or length!=src.stat().st_size: raise ValueError("Invalid GLB")
    n,t=struct.unpack("<II",f.read(8))
    if t!=0x4e4f534a: raise ValueError("Missing JSON chunk")
    doc=json.loads(f.read(n))
if not doc.get("skins") or not doc.get("animations"): raise ValueError("Missing rig or animation")
cfg=json.loads((root/"calibration.json").read_text())
if len(cfg["center"])!=3 or float(cfg["ortho_scale"])<=0: raise ValueError("Invalid calibration")
for view in ("front","back","left","right","top","bottom","front_left","front_right","back_left","back_right"):
    with Image.open(root/"reference"/(view+".png")) as im:
        if im.size!=(4096,4096): raise ValueError(view+": expected 4096 square mask")
        if im.convert("L").getextrema()[1]<=127: raise ValueError(view+": empty mask")
print(json.dumps({"sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"meshes":len(doc.get("meshes",[])),"animations":[a.get("name") for a in doc["animations"]]}))
