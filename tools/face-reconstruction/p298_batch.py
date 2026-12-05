"""P298 batch entrypoint: control/validation only; all 3D work is delegated to Blender.
The generic stage ends at P287; the explicit Iris test adapter adds P300 neutral regression. It must never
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
    started=time.monotonic();deadline=started+30*60
    os.environ['FACE_DEADLINE_MONOTONIC']=str(deadline)
    audit={"schema":"P298","character":j["id"],"kind":j["kind"],"mode":j["mode"],"api_budget":j["max_api_calls"],"run_id":os.getenv("GITHUB_RUN_ID"),"commit":os.getenv("GITHUB_SHA"),"status":"STARTED","quality_pass":False,"releaseApproved":False,"viewer_registered":False,"stages":{}}
    def save():
        audit["seconds"]=round(time.monotonic()-started,2)
        (out/"batch_audit.json").write_text(json.dumps(audit,indent=2))
    def stage(name,cmd):
        audit["stages"][name]="RUNNING";save()
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("production budget reached")
        logpath=out/(name+'.log')
        with logpath.open('w') as logfile:
            p=subprocess.Popen(cmd,cwd=ROOT,start_new_session=True,stdout=logfile,stderr=subprocess.STDOUT)
            try:
                rc=p.wait(timeout=max(1,remaining-15))
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
                audit['stages'][name]='TIMEOUT';save();raise TimeoutError(name+' time budget exceeded')
        print(logpath.read_text(errors='replace')[-24000:],flush=True)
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
        if a.trace_checkpoint_dir:
            # P300 proof of recovery from run 47468494612. This adapter is
            # explicitly Iris-only; no other character is silently substituted.
            if j["id"]!="iris" or j["mode"]!="resume":
                raise ValueError("P300 trace adapter supports only Iris resume")
            previous=Path(a.trace_checkpoint_dir).resolve()
            checkpoint=previous/"iris_P300_EDITABLE_INCOMPLETE.blend"
            resumed=checkpoint.is_file()
            if not resumed:checkpoint=previous/"iris_P291_trace_checkpoint.blend"
            if not checkpoint.is_file():raise ValueError("verified P291 trace checkpoint missing")
            if audit["input_sha256"]!="ae8695be303de8c7b1e0e6d5ae4cee17f90372c1886bd896d21c453b9c8d29a6":
                raise ValueError("Iris materials differ from the prior run; checkpoint reuse blocked")
            audit["recovery"]={"prior_run_id":47468494612,"prior_exit_code":2,"confirmed_cause":"P298 neutral geometry stage not connected","fix":"connect P300 Blender neutral regression with verified P291 checkpoint","trace_checkpoint_sha256":digest(checkpoint),"trace_checkpoint_run_id":47464714261}
            if resumed:
                audit["recovery"]={"prior_run_id":json.loads((previous.parent/"batch_audit.json").read_text())["run_id"],"prior_exit_code":2,"confirmed_cause":"four direction contour F1 below 90 percent and remaining master stages incomplete","fix":"resume best checkpoint, diagnose opposing view disagreement and apply adaptive full-height support correction","trace_checkpoint_sha256":digest(checkpoint)}
            save()
            review=out/"neutral_review"
            stage("blender_neutral_regression",["xvfb-run","-a","blender","-b","--factory-startup","--python-use-system-env","--python-exit-code","1","--python",str(TOOLS/"p300_blender_four_view_regression.py"),"--",str(src),str(previous),str(review)])
            qa=json.loads((review/"audit.json").read_text())
            if qa["source_sha256"]!=audit["input_sha256"] or not qa["glb_reimported"]:
                raise RuntimeError("P300 neutral regression evidence incomplete")
            audit["neutral_review"]={"surface_regression":{k:v for k,v in qa.get("surface_regression",{}).items() if k!="trials"},"selected":qa["selected"],"metrics":qa["selected_metrics"],"failed_gates":qa["failed_gates"],"glb_sha256":qa["glb_sha256"],"glb_reimported":qa["glb_reimported"],"checkpoint_sha256":digest(review/"iris_P300_EDITABLE_INCOMPLETE.blend")}
            audit["status"]="NEUTRAL_REVIEW_READY_FULL_MASTER_INCOMPLETE"
            audit["stages"].update(p297_full_master="PARTIAL",final_quality_gate="NOT_PASSED",viewer_delta="NOT_RUN")
            audit["restart_stage"]=qa["restart_stage"]
            audit["remaining"]=qa["remaining"]
            save()
            if qa["provisional_four_view_mask_pass"]:
                texture=out/"texture_review"
                stage("blender_uv_original_projection",["xvfb-run","-a","blender","-b","--factory-startup","--python-use-system-env","--python-exit-code","1","--python",str(TOOLS/"blender_ring_texture.py"),"--",str(src),str(review),str(texture),j["id"]])
                tq=json.loads((texture/"audit.json").read_text())
                assert tq["glb_reimported"] and tq["source_sha256"]==audit["input_sha256"]
                audit["texture_review"]=tq
                audit["status"]="TEXTURE_REVIEW_READY_FULL_MASTER_INCOMPLETE"
                audit["restart_stage"]="camera/landmarks, inspect ridge and texture correction, anatomical integration, groom and action master"
                audit["remaining"]=tq["remaining"]
                save()
                if time.monotonic()+45<deadline:
                    parts=out/"independent_parts"
                    stage("blender_independent_anatomy",["xvfb-run","-a","blender","-b","--factory-startup","--python-use-system-env","--python-exit-code","1","--python",str(TOOLS/"blender_independent_anatomy.py"),"--",str(src),str(review),str(parts),j["id"]])
                    pq=json.loads((parts/"audit.json").read_text())
                    assert pq["glb_reimported"] and pq["source_sha256"]==audit["input_sha256"]
                    audit["independent_parts"]=pq
                    audit["status"]="INDEPENDENT_PARTS_REVIEW_FULL_MASTER_INCOMPLETE"
                    audit["remaining"]=pq["remaining"]
                    save()
            print("P300 recovery audit:",json.dumps(audit),flush=True)
            return 2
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
        audit["recoverable_files"]=[str(p.relative_to(out)) for p in out.rglob("*") if p.is_file() and p.suffix in (".blend",".glb",".jpg",".json",".log")]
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
def main():
    p=argparse.ArgumentParser();p.add_argument("command",choices=["plan","run","self-test","preflight"])
    p.add_argument("--event",default="workflow_dispatch",choices=["workflow_dispatch","schedule"])
    p.add_argument("--selection",default="single",choices=["single","queue"])
    p.add_argument("--character",default="iris");p.add_argument("--kind",default="character")
    p.add_argument("--mode",default="resume");p.add_argument("--max-api-calls",type=int,default=0)
    p.add_argument("--github-output");p.add_argument("--output",default="work/p298");p.add_argument("--trace-checkpoint-dir")
    a=p.parse_args()
    if a.command=="preflight":return preflight(a)
    if a.command=="self-test":selftest();return 0
    if a.command=="plan":plan(a);return 0
    return run(a)
if __name__=="__main__":sys.exit(main())
