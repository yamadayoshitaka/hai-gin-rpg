"""Inventory and validate legacy source bytes, independently of P539."""
import base64, hashlib, io, json, zipfile
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
root=Path("assets/face-jobs")
out=Path("work/p541");out.mkdir(parents=True,exist_ok=True)
contract=json.loads(Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json").read_text())
valid={k+"/"+r["id"] for k,s in contract["sheets"].items() for r in s["slots"]}
p539=json.loads((root/"reference-registration-p539.json").read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def image_info(b):
    with Image.open(io.BytesIO(b)) as im:
        im.load()
        return {"size":list(im.size),"format":im.format,"sha256":sha(b)}
def montage(name,items):
    if not items:return
    cols=3;w=600;h=450
    for start in range(0,len(items),12):
        group=items[start:start+12]
        board=Image.new("RGB",(cols*w,((len(group)+cols-1)//cols)*h),"#252525")
        d=ImageDraw.Draw(board)
        for i,(label,raw) in enumerate(group):
            with Image.open(io.BytesIO(raw)) as im:
                pic=ImageOps.contain(im.convert("RGB"),(w-16,h-34))
            x=i%cols*w;y=i//cols*h
            board.paste(pic,(x+(w-pic.width)//2,y+28))
            d.text((x+6,y+6),label[-85:],fill="white")
        board.save(out/(name+"-"+str(start//12)+".jpg"),quality=90)
report={"sources":{},"legacy":{},"contract_total":p539["contract_total"],"prior_coverage":p539["combined_coverage"],"production_approved":0}
for p in sorted(root.glob("*/source.webp")):
    report["sources"][p.parent.name]=image_info(p.read_bytes())
def package(c,raw,label,require_complete=False):
    rows={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if n.endswith("candidate_manifest.json")]
        assert len(names)==1,(c,names)
        n=names[0];m=json.loads(z.read(n));assert m["character"]==c
        prefix=n[:-len("candidate_manifest.json")]
        for key,r in m["slots"].items():
            b=z.read(prefix+r["path"]);info=image_info(b)
            assert info["sha256"]==r["sha256"] and info["size"]==r["native_size"],key
            rows[key]=info
        if require_complete:
            assert set(rows)==valid
            assert m["identity_sha256"]==sha((root/c/"source.webp").read_bytes())
    keys=set(rows)&valid;missing=set(p539["characters"][c]["missing"])
    result={"package_sha256":sha(raw),"verified_images":len(rows),"contract_slots":len(keys),"new_candidate_slots":sorted(keys&missing),"new_candidate_count":len(keys&missing),"extra_slots":sorted(set(rows)-valid),"requires_semantic_review":True}
    report["legacy"][label]=result
    print("P541_PACKAGE",label,json.dumps(result),flush=True)
package("lucia",base64.b64decode("".join(p.read_text().strip() for p in sorted((root/"lucia/three-sheet-v1/p503-native").glob("part-*.b64"))),validate=True),"lucia_p503",True)
package("garan",(root/"garan/three-sheet-v1/p499-input.zip").read_bytes(),"garan_p499")
hero=Path("tools/face-reconstruction/templates/commander-female")
hm=json.loads((hero/"manifest.json").read_text());imgs=[];hr=[]
for r in hm["files"]:
    b=(hero/r["name"]).read_bytes();assert len(b)==r["bytes"] and gitblob(b)==r["git_blob_sha"]
    hr.append({"name":r["name"],**image_info(b)});imgs.append((r["name"],b))
imgs.insert(0,("registered identity", (root/"commander-female/source.webp").read_bytes()))
montage("heroine",imgs)
report["legacy"]["heroine"]={"verified_sheets":len(hr),"purpose":hm["purpose"],"production_input_complete":hm["production_input_complete"],"images":hr,"new_candidate_count":None}
print("P541_HEROINE",json.dumps(report["legacy"]["heroine"]),flush=True)
with zipfile.ZipFile(root/"iris/P285_iris_materials.zip") as z:
    assert z.testzip() is None
    items=[];inventory=[]
    for n in z.namelist():
        if n.lower().endswith((".png",".jpg",".jpeg",".webp")):
            b=z.read(n);inventory.append({"name":n,**image_info(b)});items.append((n,b))
    montage("iris",[("registered identity",(root/"iris/source.webp").read_bytes())]+items)
    report["legacy"]["iris"]={"verified_images":len(inventory),"images":inventory,"archive_members":z.namelist(),"new_candidate_count":None}
    print("P541_IRIS",json.dumps(report["legacy"]["iris"]),flush=True)
report["known_new_candidate_slots"]=sum(v["new_candidate_count"] or 0 for v in report["legacy"].values())
report["coverage_if_legacy_candidates_combined"]=report["prior_coverage"]+report["known_new_candidate_slots"]
report["note"]="Legacy same-character slot names and integrity verified only; do not mix different artwork variants without semantic review. Heroine and Iris mapping not inferred from filenames."
(out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("P541_SUMMARY",json.dumps({k:v for k,v in report.items() if k not in {"sources","legacy"}}),flush=True)
