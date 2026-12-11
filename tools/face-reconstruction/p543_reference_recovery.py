"""P543: recover mapped original references, keep candidate and production gates separate."""
import base64, hashlib, io, json, zipfile
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

ROOT=Path("assets/face-jobs")
TOOLS=Path("tools/face-reconstruction")
OUT=Path("work/p543")
OUT.mkdir(parents=True,exist_ok=True)
def load(p): return json.loads(p.read_text())
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
def sha(b): return hashlib.sha256(b).hexdigest()
def info(b):
    with Image.open(io.BytesIO(b)) as im:
        im.load()
        return list(im.size)
contract=load(TOOLS/"templates/three-sheet-v1/manifest.json")
valid={stage+"/"+r["id"] for stage,s in contract["sheets"].items() for r in s["slots"]}
optional={stage+"/"+r["id"] for stage,s in contract["sheets"].items() for r in s["slots"] if r["allow_absent"]}
p539=load(ROOT/"reference-registration-p539.json")
p538=load(ROOT/"candidate-catalog-p538.json")
mapped=load(TOOLS/"p537_crop_map.json")["characters"]
people={c:{} for c in p539["characters"]}
extras={}
issues=[]
dump(OUT/"recovery_status.json",{"status":"started","geometry_approved":False})
def add(c,key,b,source,priority,materialize=True):
    if key not in valid:
        extras.setdefault(c,[]).append({"slot":key,"source":source,"sha256":sha(b),"native_size":info(b)})
        return
    size=info(b)
    assert min(size)>0
    rec={"source":source,"source_sha256":sha(b),"native_size":size,"native_512_diagnostic":min(size)>=512,"priority":priority,"semantic_review_required":True,"geometry_approved":False}
    dest=people[c].setdefault(key,[])
    if any(r["source_sha256"]==rec["source_sha256"] for r in dest):return
    if materialize and c!="asshi":
        with Image.open(io.BytesIO(b)) as im:
            im.load()
            buf=io.BytesIO();im.save(buf,format="PNG")
        raw=buf.getvalue()
        target=ROOT/c/"three-sheet-v1/recovered-reference-p543"/"cells"/key/(sha(raw)+".png")
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        rec.update(path=str(target),sha256=sha(raw))
    dest.append(rec)
def check_archive(path):
    record=next(a for a in p538["archives"] if a["path"]==str(path))
    raw=path.read_bytes();assert sha(raw)==record["sha256"]
    z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None
    m=json.loads(z.read("manifest.json"));assert not m["approved"] and len(m["files"])==record["count"]
    return z,{r["filename"]:r for r in m["files"]},record["sha256"]
# Existing P539 selected-reference files: validate actual bytes. Do not copy or expose asshi imagery.
for c in people:
    root=ROOT/c/"three-sheet-v1/registered-reference-p539"
    mpath=root/"reference_manifest.json"
    if not mpath.exists():continue
    m=load(mpath);assert m["character"]==c
    for key,r in m["slots"].items():
        assert key in valid
        if c=="asshi":
            assert r["storage"]=="existing_archive_only"
            people[c].setdefault(key,[]).append({"source":{"kind":"existing_archive_only","archive":r["source_archive"],"member":r["source_member"],"crop_box":r["crop_box"]},"source_sha256":r["source_member_sha256"],"native_size":r["native_size"],"priority":20,"semantic_review_required":True,"geometry_approved":False,"publication_hold":True})
            continue
        p=root/r["path"];b=p.read_bytes()
        assert sha(b)==r["sha256"] and info(b)==r["native_size"]
        add(c,key,b,{"kind":"p539_registered_reference","path":str(p),"sha256":sha(b)},20,False)
        people[c][key][-1].update(path=str(p),sha256=sha(b))
# Recover first ZIP's mapped review-only cells (no rejected/supplement entries used automatically).
path=ROOT/"hai-gin-originals-53-transfer.zip"
z,files,archive_sha=check_archive(path)
with z:
    for c,rows in mapped.items():
        if c not in people or c=="asshi" or c=="lucia":continue
        for r in rows:
            key=r["slot"];assert key in valid
            f=files[r["source"]];assert f["status"]=="review" and f["character"]==c and not f["approved"]
            b=z.read(r["source"]);assert sha(b)==f["sha256"]
            with Image.open(io.BytesIO(b)) as im:
                assert list(im.size)==f["native_size"]
                w,h=im.size
                box=tuple(round(x*d) for x,d in zip(r["box"],(w,h,w,h)))
                assert 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
                buf=io.BytesIO();im.convert("RGB").crop(box).save(buf,format="PNG")
            add(c,key,buf.getvalue(),{"kind":"p537_mapped_review","archive":str(path),"archive_sha256":archive_sha,"member":r["source"],"member_sha256":sha(b),"crop_box":box},10)
# Original native packages: verify hashes and character, retain extra beard views.
def native(c,raw,label):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if n.endswith("candidate_manifest.json")]
        assert len(names)==1
        name=names[0];m=json.loads(z.read(name));assert m["character"]==c
        source=ROOT/c/"source.webp"
        assert source.is_file(), "missing character source: "+c
        declared=m.get("identity_sha256")
        actual=sha(source.read_bytes())
        if c=="lucia":
            assert declared==actual, "canonical Lucia identity hash mismatch"
            assert set(m["slots"])==valid
        elif declared is not None:
            assert declared==actual, "legacy identity hash mismatch: "+c
        else:
            issues.append({"character":c,"package":label,"reason":"legacy manifest has no identity_sha256","identity_verified":False,"semantic_review_required":True})
        identity_verified=declared==actual
        for key,r in m["slots"].items():
            member=name[:-len("candidate_manifest.json")]+r["path"];b=z.read(member)
            assert sha(b)==r["sha256"] and info(b)==r["native_size"]
            add(c,key,b,{"kind":"native_package","package":label,"package_sha256":sha(raw),"member":member,"identity_hash_verified":identity_verified},30 if c=="lucia" else 15)
parts=sorted((ROOT/"lucia/three-sheet-v1/p503-native").glob("part-*.b64"))
assert parts
native("lucia",base64.b64decode("".join(p.read_text().strip() for p in parts),validate=True),"lucia/p503-native")
native("garan",(ROOT/"garan/three-sheet-v1/p499-input.zip").read_bytes(),"garan/p499-input.zip")
# Iris P285: only filename-supported proposals, never infer side convention or identity approval.
# Ambiguous left/right labels remain unassigned pending visual comparison.
iris_map={
"01_bald/front.png":"bald/front","01_bald/back.png":"bald/back",
"02_hair/front.png":"hair/front","02_hair/back.png":"hair/back",
"03_groom/front.png":"assy/front","03_groom/back.png":"assy/back",
"04_expression/joy.png":"assy/joy","04_expression/anger.png":"assy/anger","04_expression/sad.png":"assy/sad",
"05_viseme/A.png":"assy/viseme_A","05_viseme/I.png":"assy/viseme_I","05_viseme/U.png":"assy/viseme_U","05_viseme/E.png":"assy/viseme_E","05_viseme/O.png":"assy/viseme_O",
"06_detail/eyes_front.png":"bald/eyes_open","06_detail/lips_closed.png":"bald/lips_closed","06_detail/mouth_open.png":"bald/lips_open","06_detail/nose_side.png":"bald/nose_side",
"07_jaw_neck/underside_neutral.png":"bald/bottom","09_eyelids/closed_front.png":"bald/eyes_closed"}
iris_path=ROOT/"iris/P285_iris_materials.zip";raw=iris_path.read_bytes()
legacy_inventory=[]
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.testzip() is None
    for member in z.namelist():
        if not member.lower().endswith((".png",".jpg",".jpeg",".webp")):continue
        b=z.read(member);name=member.removeprefix("candidate/iris/")
        slot=iris_map.get(name)
        rec={"member":member,"sha256":sha(b),"native_size":info(b),"proposed_slot":slot}
        legacy_inventory.append(rec)
        if slot:add("iris",slot,b,{"kind":"p285_filename_proposal","archive":str(iris_path),"archive_sha256":sha(raw),"member":member},5)
# Retain all six heroine sheets as visual-review inputs, no invented grid mapping.
hero=TOOLS/"templates/commander-female";heroine=[]
for r in load(hero/"manifest.json")["files"]:
    p=hero/r["name"];b=p.read_bytes()
    assert len(b)==r["bytes"] and hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==r["git_blob_sha"]
    heroine.append({"path":str(p),"sha256":sha(b),"native_size":info(b),"mapping_status":"visual_mapping_required"})
# Report unassigned source members as well, with no images for asshi.
unmapped={}
for ar in p538["archives"]:
    p=Path(ar["path"]);z,files,h=check_archive(p)
    with z:
        used=set()
        if ar["count"]==53:
            used={r["source"] for rows in mapped.values() for r in rows}
        else:
            used={r["source"] for rows in load(TOOLS/"p539_reference_map.json")["characters"].values() for r in rows}
        unmapped[str(p)]=[{"member":n,"character":r["character"],"status":r["status"]} for n,r in files.items() if r["status"] in ("review","supplement") and n not in used and r["character"]!="asshi"]
# Select one proposed reference per slot, preserving alternatives. Never mix them as approved geometry.
report={"schema":"p543-reference-recovery-v1","production_approved":0,"native_512_blocks_processing":False,"characters":{},"legacy_iris":legacy_inventory,"legacy_heroine":heroine,"unmapped_archive_members":unmapped,"extra_slots":extras,"legacy_issues":issues}
for c,slots in sorted(people.items()):
    chosen={};duplicates=[]
    for key,rs in sorted(slots.items()):
        rs.sort(key=lambda r:r["priority"],reverse=True)
        chosen[key]=rs[0]
    if c!="asshi":
        hashes={}
        for key,r in chosen.items():
            h=r["source_sha256"]
            if h in hashes:duplicates.append({"slot":key,"same_as":hashes[h],"sha256":h})
            else:hashes[h]=key
    missing=valid-set(chosen)
    required_missing=missing-optional
    proposed_optional=missing&optional
    verified_count=len(chosen)-len(duplicates)
    rec={"character":c,"source_exists":(ROOT/c/"source.webp").is_file(),"slots":slots,"preferred_review_candidates":chosen,"coverage":len(chosen),"distinct_preferred_images":verified_count,"cross_slot_duplicates":duplicates,"missing":sorted(missing),"missing_nonoptional":sorted(required_missing),"optional_missing_pending_absence_confirmation":sorted(proposed_optional),"by_stage":{k:sum(s.startswith(k+"/") for s in chosen) for k in contract["sheets"]},"production_approved":0,"geometry_started":False}
    report["characters"][c]={k:v for k,v in rec.items() if k not in ("slots","preferred_review_candidates")}
    if c!="asshi":
        dest=ROOT/c/"three-sheet-v1/recovered-reference-p543/reference_manifest.json"
        dump(dest,rec)
        # Contact sheets show the actual proposed slot image, with ambiguity preserved in report.
        pairs=[(k,Path(r["path"])) for k,r in chosen.items() if r.get("path")]
        for i in range(0,len(pairs),20):
            group=pairs[i:i+20];board=Image.new("RGB",(1000,((len(group)+3)//4)*190),"#333333");d=ImageDraw.Draw(board)
            for j,(k,p) in enumerate(group):
                x=(j%4)*250;y=(j//4)*190;d.text((x+4,y+4),k,fill="white")
                with Image.open(p) as im:
                    a=ImageOps.contain(im.convert("RGB"),(242,162))
                    board.paste(a,(x+(250-a.width)//2,y+23))
            board.save(OUT/(c+"-"+str(i//20)+".jpg"),quality=88)
    print("P543_CHARACTER",c,len(chosen),len(required_missing),len(proposed_optional),len(duplicates),flush=True)
report["coverage"]=sum(x["coverage"] for x in report["characters"].values())
report["contract_total"]=len(people)*len(valid)
report["missing"]=report["contract_total"]-report["coverage"]
report["missing_nonoptional"]=sum(len(x["missing_nonoptional"]) for x in report["characters"].values())
report["optional_missing_pending_confirmation"]=sum(len(x["optional_missing_pending_absence_confirmation"]) for x in report["characters"].values())
report["additional_candidate_coverage_vs_p539"]=report["coverage"]-p539["combined_coverage"]
dump(ROOT/"reference-recovery-p543.json",report);dump(OUT/"audit.json",report)
dump(OUT/"recovery_status.json",{"status":"candidate_recovery_complete","geometry_approved":False})
print("P543_SUMMARY",json.dumps({k:report[k] for k in ("coverage","contract_total","missing","missing_nonoptional","optional_missing_pending_confirmation","additional_candidate_coverage_vs_p539","production_approved")}),flush=True)
