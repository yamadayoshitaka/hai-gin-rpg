"""P539: persistent selected reference registration; never treat upscaling as native detail."""
import hashlib, io, json, re, zipfile
from pathlib import Path
from PIL import Image
cfg=json.loads(Path("tools/face-reconstruction/p539_reference_map.json").read_text())
contract=json.loads(Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json").read_text())
old=json.loads(Path("tools/face-reconstruction/p537_crop_map.json").read_text())["characters"]
valid={k+"/"+r["id"] for k,s in contract["sheets"].items() for r in s["slots"]}
def sha(b):return hashlib.sha256(b).hexdigest()
base=Path("assets/face-jobs")
out=Path("work/p539");out.mkdir(parents=True,exist_ok=True)
raw=Path(cfg["archive"]).read_bytes();assert sha(raw)==cfg["archive_sha256"]
catalog={};total=0;eligible=0
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    m=json.loads(z.read("manifest.json"));assert m["approved"] is False and len(m["files"])==26
    assert z.testzip() is None
    files={r["filename"]:r for r in m["files"]}
    for c,rows in cfg["characters"].items():
        assert re.fullmatch(r"[a-z0-9_-]+",c)
        dest=base/c/"three-sheet-v1"/"registered-reference-p539"
        dest.mkdir(parents=True,exist_ok=True);slots={}
        for r in rows:
            key=r["slot"];assert key in valid and key not in slots
            rec=files[r["source"]];assert rec["character"]==c and rec["status"]=="review" and not rec["approved"]
            b=z.read(r["source"]);assert sha(b)==rec["sha256"]
            with Image.open(io.BytesIO(b)) as im:
                assert list(im.size)==rec["native_size"]
                w,h=im.size;box=tuple(round(x*d) for x,d in zip(r["box"],(w,h,w,h)))
                assert 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
                crop=im.convert("RGB").crop(box)
            ok=min(crop.size)>=contract["minimum_native_short_edge"];eligible+=ok
            record={"source_archive":cfg["archive"],"source_archive_sha256":cfg["archive_sha256"],"source_member":r["source"],"source_member_sha256":rec["sha256"],"original_png_sha256_claim":rec["original_png_sha256"],"crop_box":box,"native_size":list(crop.size),"native_reference_512_met":ok,"native_resolution_blocks_processing":False,"reference_registered":True,"geometry_approved":False,"transfer_only":True,"semantic_review_required":True,"identity_source_missing":c in {"commander-male","asshi"}}
            if c!="asshi":
                p=dest/(key+".png");p.parent.mkdir(parents=True,exist_ok=True);crop.save(p,compress_level=6)
                record.update(path=str(p.relative_to(dest)),sha256=sha(p.read_bytes()))
            else:record["storage"]="existing_archive_only"
            slots[key]=record;total+=1
        (dest/"reference_manifest.json").write_text(json.dumps({"schema":"p539-registered-reference-v1","character":c,"slots":slots,"geometry_approved":False},indent=2)+"\n")
        catalog[c]=slots
# Report union, without silently converting earlier P537 candidate crops to approved inputs.
allchars=set(old)|set(catalog)|{"garan"}
report={}
for c in sorted(allchars):
    previous={r["slot"] for r in old.get(c,[])}
    if c=="garan":
        with zipfile.ZipFile(base/c/"three-sheet-v1"/"p499-input.zip") as g:
            mm=json.loads(g.read(next(n for n in g.namelist() if n.endswith("candidate_manifest.json"))))
            previous=set(mm["slots"])&valid
    new=set(catalog.get(c,{}));union=previous|new
    report[c]={"prior_candidates":len(previous),"registered_selected_reference":len(new),"new_slots":len(new-previous),"combined_reference_coverage":len(union),"missing":sorted(valid-union),"by_stage":{k:sum(x.startswith(k+"/") for x in union) for k in contract["sheets"]},"geometry_approved":0}
audit={"schema":"p539-reference-audit-v1","selected_reference_cells":total,"native_reference_512_met_selected":eligible,"native_resolution_blocks_processing":False,"production_approved":0,"new_geometry_started":False,"characters":report,"combined_coverage":sum(v["combined_reference_coverage"] for v in report.values()),"contract_total":60*len(report)}
(base/"reference-registration-p539.json").write_text(json.dumps(audit,indent=2)+"\n")
(out/"audit.json").write_text(json.dumps(audit,indent=2)+"\n")
print("P539_REFERENCE_REGISTRATION",json.dumps(audit),flush=True)
