"""P298 batch entrypoint: control/validation only; all 3D work is delegated to Blender.
The current generic stage ends at P287 reference-scene creation. It must never
pretend that a full P297 master, quality gate or public deployment exists.
"""
import argparse, datetime, hashlib, json, os, re, signal, subprocess, sys, time
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/"tools/face-reconstruction"
QUEUE=ROOT/"assets/face-jobs/batch-queue.json"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def valid_id(x):
    if not isinstance(x,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",x): raise ValueError("invalid character ID")
    return x
def validate(j):
    cid=valid_id(j["id"]); kind=j["kind"]; mode=j["mode"]; budget=j.get("max_api_calls",0)
    if kind not in ("character","mob"): raise ValueError("kind must be character or humanoid mob")
    if mode not in ("generate","resume"): raise ValueError("invalid mode")
    if type(budget) is not int or not 0<=budget<=40: raise ValueError("invalid API budget")
    if mode=="generate" and not budget: raise ValueError("explicit paid API request budget required")
    if mode=="resume" and budget: raise ValueError("resume must have zero API budget")
    return dict(id=cid,kind=kind,mode=mode,max_api_calls=budget)
def plan(a):
    if a.event=="workflow_dispatch" and a.selection=="single":
        jobs=[validate(dict(id=a.character,kind=a.kind,mode=a.mode,max_api_calls=a.max_api_calls))]
    else:
        cfg=json.loads(QUEUE.read_text())
        if cfg.get("schema")!=1 or not isinstance(cfg.get("jobs"),list): raise ValueError("bad queue")
        today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
        jobs=[]
        for j in cfg["jobs"]:
            if j.get("enabled") is not True: continue
            if a.event=="schedule":
                if j.get("run_on_jst")!=today: continue
                if j.get("mode")=="generate" and j.get("paid_schedule_approved") is not True: continue
            jobs.append(validate(j))
    if len(jobs)>10 or len({j["id"] for j in jobs})!=len(jobs): raise ValueError("max 10 distinct characters per batch")
    if sum(j["max_api_calls"] for j in jobs)>40: raise ValueError("batch API request ceiling 40")
    result={"include":jobs}
    print(json.dumps(result,separators=(",",":")))
    if a.github_output:
        with open(a.github_output,"a") as f:f.write("matrix="+json.dumps(result,separators=(",",":"))+"\nhas_jobs="+str(bool(jobs)).lower()+"\n")
def resolve(cid,mode):
    folder=ROOT/"assets/face-jobs"/cid
    if mode=="resume":
        choices=[folder/"materials.zip"]
        if cid=="iris":choices.append(folder/"P285_iris_materials.zip")
    else:choices=[folder/("source."+ext) for ext in ("png","jpg","jpeg","webp")]
    found=[p for p in choices if p.is_file() and not p.is_symlink()]
    if len(found)!=1: raise ValueError("exactly one input required: "+", ".join(str(p.relative_to(ROOT)) for p in choices))
    if not found[0].resolve().is_relative_to(folder.resolve()) or not folder.resolve().is_relative_to(ROOT):raise ValueError("unsafe input path")
    if found[0].stat().st_size>100_000_000:raise ValueError("input too large")
    return found[0]
def run(a):
    j=validate(dict(id=a.character,kind=a.kind,mode=a.mode,max_api_calls=a.max_api_calls))
    out=Path(a.output).resolve()
    if out.exists() and any(out.iterdir()):raise ValueError("output must be empty")
    out.mkdir(parents=True,exist_ok=True)
    started=time.monotonic();deadline=started+25*60
    audit={"schema":"P298","character":j["id"],"kind":j["kind"],"mode":j["mode"],"api_budget":j["max_api_calls"],"run_id":os.getenv("GITHUB_RUN_ID"),"commit":os.getenv("GITHUB_SHA"),"status":"STARTED","quality_pass":False,"releaseApproved":False,"viewer_registered":False,"stages":{}}
    def save():
        audit["seconds"]=round(time.monotonic()-started,2)
        (out/"batch_audit.json").write_text(json.dumps(audit,indent=2))
    def stage(name,cmd):
        audit["stages"][name]="RUNNING";save()
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("production budget reached")
        p=subprocess.Popen(cmd,cwd=ROOT,start_new_session=True)
        try:
            rc=p.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
            audit["stages"][name]="TIMEOUT";raise TimeoutError(name+" time budget exceeded")
        if rc:
            audit["stages"][name]="FAIL";raise RuntimeError(name+" exit "+str(rc))
        audit["stages"][name]="PASS";save()
    save()
    try:
        src=resolve(j["id"],j["mode"]);audit["input_path"]=str(src.relative_to(ROOT));audit["input_sha256"]=digest(src)
        if j["mode"]=="generate":
            if not os.getenv("OPENAI_API_KEY"):raise RuntimeError("OPENAI_API_KEY not configured")
            with Image.open(src) as im:
                if im.width*im.height>40_000_000 or min(im.size)<512 or getattr(im,"n_frames",1)!=1:raise ValueError("single still image, shortest edge >=512 required")
                from PIL import ImageOps
                im=ImageOps.exif_transpose(im).convert("RGB")
                p=out/"source.png";im.save(p)
            audit["normalized_sha256"]=digest(p)
            args=["--source",str(p),"--max-api-calls",str(j["max_api_calls"])]
            model=os.getenv("FACE_IMAGE_MODEL")
            if model:args+=["--model",model]
        else:args=["--resume-zip",str(src)]
        save()
        bridge=out/"bridge"
        stage("image_materials",[sys.executable,str(TOOLS/"p287_bridge.py"),j["id"],str(bridge)]+args)
        stage("blender_reference_scene",["xvfb-run","-a","blender","-b","--factory-startup","--python-exit-code","1","--python",str(TOOLS/"p287_blender_references.py"),"--",str(bridge/"checked"),str(bridge/"blender")])
        ref=json.loads((bridge/"blender"/"blender_reference_audit.json").read_text())
        assert ref["reference_images"]==40 and ref["blend_reopened"] and ref["character"]==j["id"]
        audit["checkpoint_sha256"]=digest(bridge/"blender"/"references.blend")
        audit["status"]="REFERENCE_READY_FULL_MASTER_NOT_CONNECTED"
        audit["stages"]["p297_full_master"]="NOT_IMPLEMENTED"
        audit["stages"]["final_quality_gate"]="NOT_RUN"
        audit["stages"]["viewer_delta"]="NOT_RUN"
        audit["restart_stage"]="P297 generic Blender master connection"
        save()
        # A deliberate nonzero result keeps Actions from showing a successful
        # completed production job when only the reference scene exists.
        return 2
    except Exception as e:
        audit["status"]="INCOMPLETE";audit["failure_reason"]=str(e)
        save();print("P298:",str(e),file=sys.stderr);return 1
def preflight(a):
    cfg=json.loads(QUEUE.read_text())
    reports=[]
    for j in cfg["jobs"]:
        cid=valid_id(j["id"])
        report={"id":cid,"enabled":j.get("enabled",False),"status":j.get("status"),"quality_verified":False,"identity_verified":False}
        if j.get("status")=="excluded_by_user_treat_as_done":
            report["input_check"]="EXCLUDED_BY_USER"
        else:
            try:
                src=resolve(cid,j["mode"])
                with Image.open(src) as im:
                    from PIL import ImageOps
                    im=ImageOps.exif_transpose(im)
                    w,h=im.size
                    report.update(width=w,height=h,format=src.suffix.lower(),source_sha256=digest(src))
                    if w*h>40_000_000 or min(w,h)<512 or getattr(im,"n_frames",1)!=1:
                        raise ValueError("source requires single original image, shortest edge >=512")
                    im.load()
                report["input_check"]="FORMAT_PASS_IDENTITY_PENDING"
            except Exception as e:
                report["input_check"]="HOLD";report["reason"]=str(e)
        reports.append(report)
    out=Path(a.output)
    out.mkdir(parents=True,exist_ok=True)
    result={"schema":"P299","count":len(reports),"no_api_calls":True,"records":reports}
    (out/"source_preflight.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("P299 SOURCE PREFLIGHT",json.dumps(result,ensure_ascii=False,separators=(",",":")))
    return 0

def selftest():
    assert validate({"id":"mob-001","kind":"mob","mode":"resume"})["max_api_calls"]==0
    assert validate({"id":"hero","kind":"character","mode":"generate","max_api_calls":36})["kind"]=="character"
    for bad in ({"id":"../x","kind":"mob","mode":"resume"},{"id":"hero","kind":"character","mode":"generate"},{"id":"hero","kind":"mob","mode":"resume","max_api_calls":1}):
        try:validate(bad)
        except ValueError:continue
        raise AssertionError("invalid job accepted")
    print("P298 validation self-test passed; no model generation or API use")
def run_single_source(a):
    """Shared zero-paid-API route. Preserve partial results, never certify inferred views."""
    cid=valid_id(a.character)
    if a.kind not in ("character","mob") or a.max_api_calls!=0:
        raise ValueError("single-source requires character/humanoid mob and zero paid API")
    src=resolve(cid,"generate")
    out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
    source_hash=digest(src)
    started=time.monotonic();deadline=started+1800
    os.environ["FACE_DEADLINE_MONOTONIC"]=str(deadline)
    audit_path=out/"batch_audit.json"
    audit={"schema":"P305" if a.command=="adaptive" else "P301","character":cid,"source_sha256":source_hash,"input_image_count":1,"api_calls":0,"quality_pass":False,"releaseApproved":False,"viewer_registered":False,"status":"RUNNING","stages":{},"run_id":os.getenv("GITHUB_RUN_ID"),"commit":os.getenv("GITHUB_SHA")}
    def save():
        audit["elapsed_seconds"]=round(time.monotonic()-started,2)
        tmp=audit_path.with_suffix(".tmp");tmp.write_text(json.dumps(audit,indent=2));tmp.replace(audit_path)
    def stage(name,cmd):
        audit["stages"][name]={"status":"RUNNING","attempts":[]};save()
        rec=audit["stages"][name]
        # Renderer fallback is already configured to native non-denoised Cycles.
        # Retry only actual transient process failures, not bad data or missing anatomy.
        for attempt in (1,2):
            remaining=deadline-time.monotonic()
            if remaining<=15:raise TimeoutError("30 minute production deadline")
            log=out/(name+"_"+str(attempt)+".log")
            with log.open("w") as fh:
                proc=subprocess.Popen(cmd,cwd=ROOT,stdout=fh,stderr=subprocess.STDOUT,start_new_session=True)
                try:rc=proc.wait(timeout=remaining-10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                    rc=124
            tail=log.read_text(errors="replace")[-16000:]
            print(tail,flush=True)
            rec["attempts"].append({"attempt":attempt,"returncode":rc,"log":log.name})
            if rc==0:rec["status"]="EXECUTED";save();return
            rec["status"]="FAILED";rec["cause"]=tail[-3000:];save()
            transient=rc in (-11,-6,75) or any(x in tail.lower() for x in ("temporarily unavailable","xvfb failed to start"))
            if not transient or attempt==2:raise RuntimeError(name+" exit "+str(rc))
    save()
    try:
        stage("landmarks",[sys.executable,str(TOOLS/"single_source_landmarks.py"),str(src),str(out/"intake")])
        if a.command=="adaptive":
            rp=out/"generated_references"
            stage("ai_reference_generation",[sys.executable,str(TOOLS/"p305_adaptive_references.py"),str(src),str(out/"intake"/"intake.json"),str(rp),"--character",cid,"--budget",str(a.reference_budget),"--backend",a.reference_backend])
            manifest_path=rp/"reference_manifest.json"
            manifest=json.loads(manifest_path.read_text())
            assert manifest["source_sha256"]==source_hash and manifest["paid_api_calls"]==0
            audit["references"]=manifest
            if manifest["missing_geometry_references"]:
                audit["status"]="REFERENCE_GAPS_REMAIN"
                audit["restart_stage"]="AI reference generation/identity and pose validation"
                audit["stages"]["blender_master"]={"status":"BLOCKED","reason":"Missing screened front, profile or rear candidate; legacy single-view fallback disabled"}
                audit["stages"]["final_quality_gate"]={"status":"NOT_RUN"}
                save();return 2
            os.environ["FACE_REFERENCE_MANIFEST"]=str(manifest_path)
            save()
        stage("blender_master",["xvfb-run","-a","blender","-b","--factory-startup","--python-use-system-env","--python-exit-code","1","--python",str(TOOLS/"blender_single_source_review.py"),"--",str(src),str(out/"intake"),str(out/"review"),cid])
        q=json.loads((out/"review"/"audit.json").read_text())
        assert q["source_sha256"]==source_hash
        audit["result"]=q
        audit["status"]="REVIEW_INCOMPLETE"
        audit["restart_stage"]="review source-traced hair, seam/collision regression and calibrated four-view/action quality"
        audit["missing_references"]=q.get("integration",{}).get("hair",{}).get("requested_views",[])
        audit["stages"]["final_quality_gate"]={"status":"NOT_PASSED","reason":"P245 equivalence not verified; independent source views, seam/collision and full motion tests required"}
        save()
        return 2
    except Exception as exc:
        audit["status"]="INCOMPLETE";audit["failure_reason"]=str(exc)
        refpath=out/"generated_references"/"reference_manifest.json"
        if refpath.is_file():audit["references"]=json.loads(refpath.read_text())
        audit["recoverable_files"]=[str(x.relative_to(out)) for x in out.rglob("*") if x.is_file()]
        save();print("P301:",str(exc),file=sys.stderr);return 1

def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["plan","run","single-source","adaptive","self-test","preflight"])
    p.add_argument("--event",default="workflow_dispatch",choices=["workflow_dispatch","schedule"])
    p.add_argument("--selection",default="single",choices=["single","queue"])
    p.add_argument("--character",default="iris");p.add_argument("--kind",default="character")
    p.add_argument("--mode",default="resume");p.add_argument("--max-api-calls",type=int,default=0)
    p.add_argument("--reference-budget",type=int,default=3)
    p.add_argument("--reference-backend",choices=["local","registered"],default="local")
    p.add_argument("--github-output");p.add_argument("--output",default="work/p298")
    a=p.parse_args()
    if a.command in ("single-source","adaptive"):return run_single_source(a)
    if a.command=="preflight":return preflight(a)
    if a.command=="self-test":selftest();return 0
    if a.command=="plan":plan(a);return 0
    return run(a)
if __name__=="__main__":sys.exit(main())
