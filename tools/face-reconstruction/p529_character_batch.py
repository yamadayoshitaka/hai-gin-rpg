"""Character-scoped source inventory and provenance. No paid generation."""
import argparse,base64,hashlib,io,json,re,shutil,zipfile
from pathlib import Path
from PIL import Image
from p498_generation_requests import prepare
ROOT=Path("assets/face-jobs")
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def read(p):return json.loads(p.read_text())
def root(c):
    assert re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",c),"invalid character ID"
    p=ROOT/c;assert (p/"source.webp").is_file(),"registered source missing"
    return p
def package(p,raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]==p.name and m["identity_sha256"]==sha((p/"source.webp").read_bytes())
        expected={k+"/"+s["id"] for k,v in read(T)["sheets"].items() for s in v["slots"]}
        assert set(m["slots"])==expected,"incomplete slot contract"
        for k,r in m["slots"].items():
            rel=Path(r["path"]);assert not rel.is_absolute() and ".." not in rel.parts
            b=z.read(str(rel));assert sha(b)==r["sha256"]
            with Image.open(io.BytesIO(b)) as im:
                assert im.format=="PNG" and list(im.size)==r["native_size"];im.load()
    return m
def unpack_parts(folder):
    parts=sorted(folder.glob("part-*.b64"));assert parts,"no registered native package"
    return base64.b64decode("".join(x.read_text().strip() for x in parts),validate=True)
def register(p,zipfile_path,originals):
    raw=zipfile_path.read_bytes();m=package(p,raw)
    s=p/"three-sheet-v1";idx=s/"source_versions.json";h=sha(raw)
    old=read(idx) if idx.exists() else {"character":p.name,"identity_sha256":m["identity_sha256"],"current":None,"previous":None,"versions":{}}
    assert old["character"]==p.name and old["identity_sha256"]==m["identity_sha256"]
    dest=s/"source-archive"/h;dest.mkdir(parents=True,exist_ok=True)
    # Store untouched source sheets and native package; Git preserves prior history.
    sheet_records={}
    for key,path in originals.items():
        with Image.open(path) as im:
            assert im.format=="PNG";im.load();size=list(im.size)
        b=path.read_bytes();target=dest/(key+"-"+sha(b)+".png");target.write_bytes(b)
        sheet_records[key]={"path":str(target.relative_to(s)),"sha256":sha(b),"native_size":size}
    chunks=base64.b64encode(raw).decode("ascii")
    native=s/"p503-native";native.mkdir(parents=True,exist_ok=True)
    for q in native.glob("part-*.b64"):q.unlink()
    for i in range(0,len(chunks),480000):
        name="part-%05d.b64"%(i//480000)
        chunk=chunks[i:i+480000]+"\n"
        (dest/name).write_text(chunk);(native/name).write_text(chunk)
    old["versions"][h]={"package_sha256":h,"native_parts":len(list(dest.glob("part-*.b64"))),"original_sheets":sheet_records,"slot_count":len(m["slots"]),"semantic_approved":False}
    if old["current"]!=h:old["previous"]=old["current"];old["current"]=h
    dump(idx,old)
def preflight(p,out):
    out.mkdir(parents=True,exist_ok=True)
    prepare(p.name,out/"requests")
    s=p/"three-sheet-v1";status={"character":p.name,"identity_sha256":sha((p/"source.webp").read_bytes()),"paid_api_calls":0,"model_generated":False,"releaseApproved":False}
    missing=[]
    for rel in ("p503-native","hair-source-v2/layout.json","hair-source-v2/assembly_registration.json","geometry_profile.json"):
        if not (s/rel).exists():missing.append(rel)
    status["missing"]=missing
    if not missing:
        raw=unpack_parts(s/"p503-native");m=package(p,raw)
        profile=read(s/"geometry_profile.json")
        assert profile["character"]==p.name and profile["identity_sha256"]==status["identity_sha256"]
        assert profile["front_png_sha256"]==m["slots"]["bald/front"]["sha256"]
        assert set(profile["vowel_traces"])==set("AIUEO")
        for v,tr in profile["vowel_traces"].items():
            assert tr["source_sha256"]==m["slots"]["assy/viseme_"+v]["sha256"]
            assert len(tr["x"])>=5 and len(tr["rows"])==4 and all(len(row)==len(tr["x"]) for row in tr["rows"])
        assert set(profile["ears"])=={"L","R"}
        cfg=read(s/"hair-source-v2/assembly_registration.json")
        assert cfg["character"]==p.name and cfg["identity_sha256"]==status["identity_sha256"]
        assert Path(cfg["speech_review"]["audio"]).is_file(),"same-character speech source required"
        status["package_sha256"]=sha(raw)
    status["status"]="MATERIALS_REQUIRED" if missing else "READY_FOR_REVIEW_GEOMETRY"
    dump(out/"intake_status.json",status)
    print(json.dumps(status,ensure_ascii=False),flush=True)
    return not missing
def main():
    a=argparse.ArgumentParser();a.add_argument("character");sp=a.add_subparsers(dest="cmd",required=True)
    q=sp.add_parser("preflight");q.add_argument("--out",type=Path,required=True)
    q=sp.add_parser("register");q.add_argument("--package",type=Path,required=True)
    for k in ("bald","hair","assy"):q.add_argument("--"+k,type=Path,required=True)
    q=sp.add_parser("head-proof");q.add_argument("--out",type=Path,required=True)
    q=sp.add_parser("inventory");q.add_argument("--out",type=Path,required=True)
    x=a.parse_args();p=root(x.character)
    if x.cmd=="preflight":raise SystemExit(0 if preflight(p,x.out) else 2)
    if x.cmd=="register":register(p,x.package,{k:getattr(x,k) for k in ("bald","hair","assy")})
    if x.cmd=="head-proof":
        h=Path("work/p516/P516_head_assy.glb");assert h.is_file() and h.stat().st_size>20
        dump(x.out,{"character":p.name,"identity_sha256":sha((p/"source.webp").read_bytes()),"head_sha256":sha(h.read_bytes())})
    if x.cmd=="inventory":
        records=[]
        for folder in sorted(ROOT.iterdir()):
            source=folder/"source.webp"
            if not source.is_file():continue
            idx=folder/"three-sheet-v1/source_versions.json"
            with Image.open(source) as im:size=list(im.size)
            records.append({"character":folder.name,"original":str(source),"original_sha256":sha(source.read_bytes()),"native_size":size,"versions":read(idx) if idx.exists() else None,"legacy_native_package":(folder/"three-sheet-v1/p503-native").is_dir()})
        dump(x.out,{"characters":records})
if __name__=="__main__":main()
