"""P545: only the two December 11 transfer ZIPs, no old native/recovered inputs."""
import argparse, hashlib, io, json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from PIL import Image

ROOT=Path("assets/face-jobs")
TOOLS=Path("tools/face-reconstruction")
CHARACTERS=("altea","asshi","commander-female","commander-male","edo","elne","fio","garan","grad","iris","lucia","shion")
DETAIL={"eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right","hairline_attach","ear_nape_attach","oral_teeth","eye_lid_attach","roots"}
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text())
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
def catalog():
    cat=load(ROOT/"candidate-catalog-p538.json")
    assert [Path(a["path"]).name for a in cat["archives"]]==["hai-gin-originals-53-transfer.zip","hai-gin-originals-selected-26.zip"]
    archives=[]
    seen=set(); originals=set()
    for a in cat["archives"]:
        raw=Path(a["path"]).read_bytes()
        assert sha(raw)==a["sha256"]
        assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==a["git_blob"]
        z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None
        m=json.loads(z.read("manifest.json"));assert not m["approved"] and len(m["files"])==a["count"]
        assert len(set(z.namelist()))==len(z.namelist())
        records={}
        for r in m["files"]:
            n=r["filename"];b=z.read(n)
            assert r["status"] in {"review","supplement","rejected"}
            assert n.split("/")[:2]==[r["status"],r["character"]] and not r["approved"]
            assert sha(b)==r["sha256"] and len(b)==r["bytes"]
            assert r["sha256"] not in seen and r["original_png_sha256"] not in originals
            seen.add(r["sha256"]);originals.add(r["original_png_sha256"])
            with Image.open(io.BytesIO(b)) as im:
                assert im.format=="WEBP" and list(im.size)==r["native_size"];im.load()
            records[n]=r
        archives.append((a,z,records))
    assert len(seen)==79
    assert sum(r["status"]=="review" for _,_,rows in archives for r in rows.values())==64
    return archives
def prepare(c,work):
    contract=load(TOOLS/"templates/three-sheet-v1/manifest.json")
    valid={stage+"/"+r["id"] for stage,s in contract["sheets"].items() for r in s["slots"]}
    optional={stage+"/"+r["id"] for stage,s in contract["sheets"].items() for r in s["slots"] if r["allow_absent"]}
    maps=[load(TOOLS/"p537_crop_map.json")["characters"].get(c,[]),load(TOOLS/"p539_reference_map.json")["characters"].get(c,[])]
    archives=catalog()
    newer_stages={r["slot"].split("/")[0] for r in maps[1]}
    # Do not silently fill a newly replaced stage from an older sheet.
    # The two archives are the only allowed bytes; no P543, P544, P285, P499, or old GLBs.
    selected={}; superseded=[]; mapped_members=set()
    for i,rows in enumerate(maps):
        a,z,records=archives[i]
        for r in rows:
            key=r["slot"];assert key in valid
            n=r["source"];rec=records[n];assert rec["character"]==c and rec["status"]=="review"
            mapped_members.add((i,n))
            if i==0 and key.split("/")[0] in newer_stages:
                superseded.append(key);continue
            assert key not in selected
            b=z.read(n);assert sha(b)==rec["sha256"]
            with Image.open(io.BytesIO(b)) as im:
                w,h=im.size;box=tuple(round(x*d) for x,d in zip(r["box"],(w,h,w,h)))
                assert 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
                crop=im.convert("RGB").crop(box)
            p=work/(key+".png");p.parent.mkdir(parents=True,exist_ok=True);crop.save(p)
            selected[key]={"path":key+".png","sha256":sha(p.read_bytes()),"native_size":list(crop.size),"kind":"detail" if key.split("/")[-1] in DETAIL else "silhouette","source_archive":a["path"],"archive_sha256":a["sha256"],"source_member":n,"member_sha256":rec["sha256"],"original_png_sha256_claim":rec["original_png_sha256"],"crop_box":box,"native_512_diagnostic":min(crop.size)>=512,"semantic_review_required":True}
    # Exact decoded pixel identity; duplicate slots never counted as two independent references.
    hashes={};duplicates=[]
    for key,r in sorted(selected.items()):
        h=r["sha256"]
        if h in hashes:duplicates.append({"slot":key,"same_as":hashes[h]})
        else:hashes[h]=key
    all_review=[(i,n,r) for i,(_,_,records) in enumerate(archives) for n,r in records.items() if r["character"]==c and r["status"]=="review"]
    unmapped=[{"archive":archives[i][0]["path"],"member":n,"stage":r["stage"]} for i,n,r in all_review if (i,n) not in mapped_members]
    for _,z,_ in archives:z.close()
    m={"schema":"p499-native-candidates-v1","character":c,"slots":selected}
    dump(work/"candidate_manifest.json",m)
    missing=valid-set(selected)
    report={"character":c,"review_sheet_count":len(all_review),"mapped_cells":len(selected),"distinct_cells":len(selected)-len(duplicates),"duplicates":duplicates,"unmapped_review_sheets":unmapped,"older_stage_cells_held":sorted(set(superseded)),"missing":sorted(missing),"missing_nonoptional":sorted(missing-optional),"optional_missing_pending_confirmation":sorted(missing&optional),"by_stage":{k:sum(x.startswith(k+"/") for x in selected) for k in contract["sheets"]},"identity_source_exists":(ROOT/c/"source.webp").is_file(),"native_512_gate":False,"geometry_approved":0,"semantic_review_required":True,"source_scope":"today_two_transfer_archives_only"}
    return m,report
def run_sr(c,work,out,model):
    # Use the established free FSRCNN processor. If a cell errors, isolate it
    # so other cells are still inspected; do not label the failed cell as passed.
    def run(inp,dst):
        return subprocess.run([sys.executable,str(TOOLS/"p499_alpha_superres.py"),"--character",c,"--model",str(model),"--input-dir",str(inp),"--out",str(dst),"--long-edge","4096"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    m=load(work/"candidate_manifest.json")
    if not m["slots"]:return {},{},{}
    dst=out/"working"
    r=run(work,dst)
    if r.returncode==0:
        a=load(dst/"audit.json");return a["slots"],a["blocked_slots"],{}
    # Never publish private-image logs or intermediate images for asshi.
    if c!="asshi":(out/"initial_failure.txt").write_text(r.stdout[-18000:])
    good={};blocked={};errors={}
    for key,rec in m["slots"].items():
        one=out/"retry-input";target=one/rec["path"];target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(work/rec["path"],target);dump(one/"candidate_manifest.json",{**m,"slots":{key:rec}})
        result=run(one,out/"retry-output")
        if result.returncode==0:
            a=load(out/"retry-output/audit.json");good.update(a["slots"]);blocked.update(a["blocked_slots"])
            if c!="asshi" and (out/"retry-output"/key/"review.jpg").exists():
                p=out/"retry-reviews"/key/"review.jpg";p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(out/"retry-output"/key/"review.jpg",p)
        else:
            errors[key]="processing_failed"
            if c!="asshi":
                p=out/"retry-errors"/(key+".txt");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(result.stdout[-8000:])
        shutil.rmtree(one,ignore_errors=True);shutil.rmtree(out/"retry-output",ignore_errors=True)
    return good,blocked,errors
def main():
    p=argparse.ArgumentParser();p.add_argument("--character",choices=CHARACTERS,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    c=a.character;a.out.mkdir(parents=True,exist_ok=True)
    # Personal-photo-derived mob: temporary workspace only, aggregate numbers only.
    with tempfile.TemporaryDirectory(prefix="p545-") as temp:
        root=Path(temp);work=root/"input";work.mkdir()
        m,report=prepare(c,work)
        private=c=="asshi";scratch=root/"output" if private else a.out;scratch.mkdir(exist_ok=True)
        good,blocked,errors=run_sr(c,work,scratch,a.model.resolve())
        assert set(good)|set(blocked)|set(errors)==set(m["slots"])
        assert not(set(good)&set(blocked) or set(good)&set(errors) or set(blocked)&set(errors))
        assert all(max(r["working_size"])==4096 for r in good.values())
        failed=sorted(k for k,r in good.items() if not r["numeric_review_pass"])
        duplicate_keys={r["slot"] for r in report["duplicates"]}
        passed=[k for k,r in good.items() if r["numeric_review_pass"] and k not in duplicate_keys]
        report.update(processed_4k=len(good),numeric_pass=len(passed),numeric_fail=len(failed),blocked=len(blocked),processing_errors=len(errors),numeric_pass_slots=sorted(passed),numeric_fail_slots=failed,blocked_slots=sorted(blocked),error_slots=sorted(errors),geometry_started=False)
        if private:
            report={k:v for k,v in report.items() if k not in {"duplicates","unmapped_review_sheets","older_stage_cells_held","missing","missing_nonoptional","optional_missing_pending_confirmation","numeric_pass_slots","numeric_fail_slots","blocked_slots","error_slots"}}
            report.update(publication_hold=True,private_images_persisted=False)
        else:
            dump(a.out/"source_manifest.json",m)
            dump(a.out/"quality_audit.json",{"slots":good,"blocked_slots":blocked,"errors":errors})
        dump(a.out/"summary.json",report)
        print("P545_SUMMARY",json.dumps({k:report[k] for k in ("character","review_sheet_count","mapped_cells","distinct_cells","processed_4k","numeric_pass","numeric_fail","blocked","processing_errors","geometry_approved")}),flush=True)
        if errors:raise SystemExit(2)
if __name__=="__main__":main()
