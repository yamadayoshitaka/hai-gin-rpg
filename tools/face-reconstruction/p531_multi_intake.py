"""One invocation inventories all selected characters; never invents missing sources."""
import argparse,hashlib,json,re,zipfile,base64
from pathlib import Path
from PIL import Image
from p529_character_batch import package,unpack_parts
from p498_generation_requests import prepare
ROOT=Path("assets/face-jobs")
CONFIG=ROOT/"priority-ten.json"
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def scan(row,out):
    c=row["id"];assert re.fullmatch(r"[a-z0-9_-]+",c)
    root=ROOT/c;s=root/"three-sheet-v1";dest=out/c
    dest.mkdir(parents=True,exist_ok=True)
    status={"character":c,"name":row["name"],"source":row.get("source"),"identity_verified":False,"source_registered":False,"slots_registered":0,"missing_slots":[],"model_generated":False,"releaseApproved":False}
    spec=json.loads(T.read_text());allslots={k+"/"+v["id"] for k,spec0 in spec["sheets"].items() for v in spec0["slots"]}
    src=root/"source.webp"
    if not src.is_file():
        status["missing_slots"]=sorted(allslots);status["status"]="IDENTITY_SOURCE_REQUIRED"
        if row.get("candidate"):
            p=Path(row["candidate"]);assert p.is_file() and blob(p)==row["candidate_blob"]
            status["identity_candidate"]={"path":str(p),"sha256":sha(p),"approval_required":True}
        if row.get("legacy"):
            p=Path(row["legacy"])
            if p.is_file():
                with zipfile.ZipFile(p) as z:status["legacy_materials"]={"path":str(p),"sha256":sha(p),"image_entries":sum(n.lower().endswith((".png",".jpg",".webp",".jpeg")) for n in z.namelist()),"reuse_review_required":True}
        write(dest/"identity_request.json",status)
        return status
    assert row.get("git_blob") is None or blob(src)==row["git_blob"],"source changed"
    with Image.open(src) as im:im.load();status["source_size"]=list(im.size)
    status.update(source=str(src),identity_sha256=sha(src),source_registered=True)
    registered=set()
    native=s/"p503-native"
    if native.is_dir():
        m=package(root,unpack_parts(native))
        registered=set(m["slots"])
        status["native_package_sha256"]=hashlib.sha256(unpack_parts(native)).hexdigest()
    reg=s/"registry.json"
    if not reg.exists():
        write(reg,{"schema":spec["schema"],"character":c,"template_sha256":sha(T),"identity_sha256":sha(src),"slots":{},"sheets":{}})
    if reg.exists():
        r=json.loads(reg.read_text());assert r["character"]==c and r["identity_sha256"]==sha(src)
        status["approved_slots"]=sum(v.get("state")=="approved" for v in r["slots"].values())
        for k,v in r["slots"].items():
            if v.get("state")=="approved":
                q=s/v["path"];assert q.is_file() and sha(q)==v["sha256"];registered.add(k)
            elif v.get("state")=="absent" and v.get("reason") and v.get("reviewer") and any(k==n+"/"+z["id"] and z["allow_absent"] for n,t in spec["sheets"].items() for z in t["slots"]):registered.add(k)
    status["slots_registered"]=len(registered)
    status["registry_path"]=str(reg)
    status["identity_review_required"]=True
    status["missing_slots"]=sorted(allslots-registered)
    status["missing_geometry_inputs"]=[x for x in ("p503-native","hair-source-v2/layout.json","hair-source-v2/assembly_registration.json","geometry_profile.json") if not (s/x).exists()]
    if row.get("legacy") and Path(row["legacy"]).is_file():
        status["legacy_materials"]={"path":row["legacy"],"preserved":True,"new_pipeline_reuse_approved":False}
    status["status"]="MATERIALS_REQUIRED" if status["missing_slots"] else "MATERIALS_PRESENT_REVIEW_REQUIRED" if status["missing_geometry_inputs"] else "GEOMETRY_PREFLIGHT_REQUIRED"
    # Use common fixed template, but exclude already registered slots even in legacy packages.
    if status["missing_slots"]:
        prepare(c,dest/"requests")
        r=json.loads((dest/"requests/generation_requests.json").read_text())
        for q in r["requests"]:
            pending=[v for v in q["pending_slots"] if q["stage"]+"/"+v in status["missing_slots"]]
            q["pending_slots"]=pending
            q["status"]="AWAITING_IMAGE_GENERATION" if pending else "REUSE_REGISTERED"
            p=dest/"requests"/q["stage"]
            write(p/"request.json",q)
            (p/"prompt.txt").write_text((p/"prompt.txt").read_text()+"\nProduce only these unregistered slots: "+", ".join(pending)+"\nPreserve all existing slots.\n")
        write(dest/"requests/generation_requests.json",r)
    return status
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);a.add_argument("--characters",default="");q=a.parse_args()
    cfg=json.loads(CONFIG.read_text());rows=cfg["characters"]
    if q.characters:
        ids=q.characters.split(",");assert len(ids)==len(set(ids)) and 1<=len(ids)<=10
        known={x["id"]:x for x in rows}
        rows=[known.get(c,{"id":c,"name":c}) for c in ids]
    assert len(rows)<=10 and not set(x["id"] for x in rows)&set(cfg["protected"])
    results=[]
    for row in rows:
        try:s=scan(row,q.out)
        except Exception as e:s={"character":row["id"],"name":row["name"],"status":"INPUT_ERROR","reason":str(e) or type(e).__name__,"model_generated":False}
        results.append(s);write(q.out/row["id"]/"status.json",s)
    write(q.out/"batch_status.json",{"count":len(results),"results":results,"paid_api_calls":0,"production_started":False})
    print(json.dumps(results,ensure_ascii=False),flush=True)
    # An inventory job is successful only if scans execute; pending inputs are explicit states.
    return int(any(s["status"]=="INPUT_ERROR" for s in results))
if __name__=="__main__":raise SystemExit(main())
