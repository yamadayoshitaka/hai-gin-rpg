"""Image recognition candidate mode using the existing resumable registration runner."""
import argparse,json,sys,tempfile,shutil
from pathlib import Path
from checkpoint import save,file_hash,artifact
from runner import run
MODULE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(MODULE))
import recognition_job as job

def execute(request, work):
    req=json.loads(Path(request).read_text())
    root=Path(work).resolve()/job.ident(req["objectId"])
    root.mkdir(parents=True,exist_ok=True)
    materials=json.loads((MODULE/"materials.json").read_text())
    def validate(root,inputs,deps):
        job.validate(req,materials)
        sources=job.registered_sources(req,MODULE)
        save(root/"validated.json",{"request":req,"sources":[{"path":s["path"],"sha256":h} for s,p,h in sources]})
        return ["validated.json"]
    def recognition(root,inputs,deps):
        # Never overwrite master or generated GLBs. Replace old work only after success.
        with tempfile.TemporaryDirectory(dir=root,prefix="recognition-") as td:
            path=Path(td)/"candidate"
            job.run(request,path,MODULE)
            dest=root/"candidate"
            if dest.exists(): shutil.rmtree(dest)
            path.replace(dest)
        return [p.relative_to(root).as_posix() for p in sorted(dest.rglob("*")) if p.is_file()]
    def verify(root,inputs,deps):
        for r in deps["recognition"]:
            if artifact(root,r["path"])!=r: raise ValueError("candidate artifact changed")
        quality=json.loads((root/"candidate/quality-report.json").read_text())
        if quality["registrationReady"] or not quality["reviewRequired"]: raise ValueError("approval policy violated")
        if quality["glbSha256"]!=file_hash(root/"candidate/candidate.glb"): raise ValueError("GLB digest mismatch")
        save(root/"verify.json",dict(quality,status="review_required",approvalRequired=True,publicationAllowed=False))
        return ["verify.json"]
    stages=[{"id":"validate","dependsOn":[]},{"id":"recognition","dependsOn":["validate"]},{"id":"verify","dependsOn":["recognition"]}]
    # Include actual bytes and implementation in checkpoint fingerprint, not request alone.
    source_hashes=[{"path":s["path"],"sha256":h} for s,p,h in job.registered_sources(req,MODULE)]
    versions={p.relative_to(MODULE).as_posix():file_hash(p) for p in sorted(MODULE.glob("*.py"))}
    versions.update({p.relative_to(MODULE).as_posix():file_hash(p) for p in sorted((MODULE/"registration").glob("*.py"))})
    versions.update({name:file_hash(MODULE/name) for name in ("asset-transfer.json","materials.json","action-master.json")})
    result=run(stages,{"validate":validate,"recognition":recognition,"verify":verify},root,root/"checkpoint.json",
               {"request":req,"sources":source_hashes},{s["id"]:versions for s in stages})
    save(root/"result.json",result)
    print(json.dumps({"objectId":req["objectId"],"status":result["status"],"stages":{k:v["status"] for k,v in result["stages"].items()}},ensure_ascii=False))
    return 0 if result["status"]=="success" else 1

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("request"); p.add_argument("--work",default="work/recognition")
    a=p.parse_args(); raise SystemExit(execute(a.request,a.work))
