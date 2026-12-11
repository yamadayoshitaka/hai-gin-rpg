"""Prepare registered P539 cells for P499 without a 512px native gate."""
import argparse, hashlib, json, shutil
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument("--character",required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
root=Path("assets/face-jobs")/a.character/"three-sheet-v1/registered-reference-p539"
m=json.loads((root/"reference_manifest.json").read_text())
assert m["character"]==a.character and not m["geometry_approved"]
a.out.mkdir(parents=True,exist_ok=True)
slots={}
detail={"eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right","hairline_attach","ear_nape_attach","oral_teeth","eye_lid_attach"}
for key,r in m["slots"].items():
    f=(root/r["path"]).resolve()
    assert f.is_relative_to(root.resolve()) and hashlib.sha256(f.read_bytes()).hexdigest()==r["sha256"]
    with Image.open(f) as im:
        assert list(im.size)==r["native_size"]
        im.load()
    dst=a.out/(key+".png");dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    kind="detail" if key.split("/")[-1] in detail else "silhouette"
    slots[key]={"path":key+".png","sha256":r["sha256"],"native_size":r["native_size"],"kind":kind,"source":r,"native_resolution_blocks_processing":False}
(a.out/"candidate_manifest.json").write_text(json.dumps({"schema":"p499-native-candidates-v1","character":a.character,"slots":slots},indent=2))
print("P540_INPUT",a.character,len(slots),flush=True)
