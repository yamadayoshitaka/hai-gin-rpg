"""P537: crop only mapped review candidates from immutable P536 ZIP; never approve geometry."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
from PIL import Image
P=Path("assets/face-jobs/hai-gin-originals-53-transfer.zip")
cfg=json.loads(Path("tools/face-reconstruction/p537_crop_map.json").read_text())
contract=json.loads(Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json").read_text())
valid={stage+"/"+r["id"] for stage,s in contract["sheets"].items() for r in s["slots"]}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("--character",required=True);a.add_argument("--out",type=Path,required=True);a=a.parse_args()
    rows=cfg["characters"][a.character];a.out.mkdir(parents=True,exist_ok=True)
    slots={}
    with zipfile.ZipFile(P) as z:
        m=json.loads(z.read("manifest.json"))
        assert m["approved"] is False and len(m["files"])==53
        files={r["filename"]:r for r in m["files"]}
        for r in rows:
            key=r["slot"];assert key in valid and key not in slots
            rec=files[r["source"]];assert rec["status"]=="review" and rec["character"]==a.character and not rec["approved"]
            raw=z.read(r["source"]);assert sha(raw)==rec["sha256"]
            with Image.open(io.BytesIO(raw)) as im:
                assert list(im.size)==rec["native_size"]
                w,h=im.size;box=tuple(round(x*d) for x,d in zip(r["box"],(w,h,w,h)))
                assert 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
                crop=im.convert("RGB").crop(box)
            name=key+".png";p=a.out/name;p.parent.mkdir(parents=True,exist_ok=True);crop.save(p)
            kind="detail" if key.split("/")[-1] in {"eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right","hairline_attach","ear_nape_attach","oral_teeth","eye_lid_attach"} or key.startswith("assy/viseme_") and a.character not in {"shion"} else "silhouette"
            slots[key]={"path":name,"sha256":sha(p.read_bytes()),"native_size":list(crop.size),"kind":kind,"source_transfer_webp":r["source"],"source_webp_sha256":rec["sha256"],"original_png_sha256":rec["original_png_sha256"],"crop_box":box,"native_resolution_pass":min(crop.size)>=contract["minimum_native_short_edge"],"transfer_only":True,"approved":False}
    report={"schema":"p499-native-candidates-v1","character":a.character,"slots":slots,"mapped_count":len(slots),"contract_count":len(valid),"missing":sorted(valid-set(slots)),"geometry_approved_count":0,"source_is_lossy_transfer":True,"semantic_review_required":True}
    (a.out/"candidate_manifest.json").write_text(json.dumps(report,indent=2))
    print("P537_CROPS_READY",a.character,len(slots),"/",len(valid),flush=True)
if __name__=="__main__":main()
