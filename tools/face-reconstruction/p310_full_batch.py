"""P310 merge independently generated safe candidates and execute Blender.
Only a review model is produced until identity, camera and P245 quality are verified.
"""
import sys,os,json,hashlib,shutil,time,subprocess,traceback,signal
from pathlib import Path
from PIL import Image,ImageDraw
from p298_batch import resolve,valid_id
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    cid=valid_id(sys.argv[1]);base=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve();out.mkdir(parents=True,exist_ok=True)
    refs=out/"generated_references";refs.mkdir(exist_ok=True)
    audit={"schema":"P310","character":cid,"status":"STARTED","paid_api_calls":0,"releaseApproved":False,"quality_pass":False,"blender_executed":False,"stages":{}}
    def save():
        (out/"batch_audit.json").write_text(json.dumps(audit,indent=2));print("P310",json.dumps(audit),flush=True)
    save()
    try:
        src=resolve(cid,"generate");source_hash=sha(src)
        deadline_epoch=float(os.environ.get("FACE_DEADLINE_EPOCH",time.time()+1800))
        deadline=time.monotonic()+max(0,deadline_epoch-time.time())
        os.environ["FACE_DEADLINE_MONOTONIC"]=str(deadline)
        manifest={"schema":"P310","character":cid,"source_sha256":source_hash,"paid_api_calls":0,"cells":{},"candidate_failures":{},"identity_verified":False,"camera_calibrated":False,"releaseApproved":False,"required_geometry":["bald_front","bald_side","bald_back","bald_side_right"],"required_hair_views":["hair_front","hair_side","hair_back","hair_side_right"],"requested_adaptive":["hair_front","bald_front","bald_side","bald_back","bald_side_right","hair_side","hair_back","hair_side_right","closed_eyes","mouth_open"]}
        for mp in sorted(base.rglob("reference_manifest.json")):
            m=json.loads(mp.read_text())
            if m.get("source_sha256")!=source_hash or m.get("paid_api_calls")!=0:raise ValueError("checkpoint provenance mismatch")
            for name,e in m.get("cells",{}).items():
                if name not in manifest["requested_adaptive"]:continue
                if not e.get("path") or e.get("safety_pass") is not True:
                    manifest["candidate_failures"][name]=e;continue
                path=mp.parent/e["path"]
                if path.parent!=mp.parent or sha(path)!=e["sha256"]:raise ValueError("candidate image hash mismatch")
                old=manifest["cells"].get(name)
                if old and old["sha256"]!=e["sha256"]:raise ValueError("ambiguous candidate: "+name)
                entry=dict(e,path=name+".png",identity_verified=False)
                shutil.copyfile(path,refs/entry["path"])
                if e.get("landmarks_path"):
                    lp=mp.parent/e["landmarks_path"];data=json.loads(lp.read_text())
                    if data.get("source_sha256")!=e["sha256"] or len(data.get("landmarks",[]))!=478:raise ValueError("landmark provenance mismatch")
                    entry["landmarks_path"]=name+"_landmarks.json";shutil.copyfile(lp,refs/entry["landmarks_path"])
                elif old and old.get("landmarks_path"):entry["landmarks_path"]=old["landmarks_path"]
                manifest["cells"][name]=entry
        def valid(n):
            e=manifest["cells"].get(n,{})
            return e.get("format_pose_candidate_pass") is True and e.get("safety_pass") is True and (n=="bald_back" or bool(e.get("landmarks_path")))
        manifest["missing_geometry_references"]=[n for n in manifest["required_geometry"] if not valid(n)]
        manifest["missing_hair_views"]=[n for n in manifest["required_hair_views"] if not manifest["cells"].get(n,{}).get("format_pose_candidate_pass")]
        manifest["missing_optional_references"]=[n for n in manifest["requested_adaptive"] if n not in manifest["required_geometry"] and not manifest["cells"].get(n,{}).get("format_pose_candidate_pass")]
        manifest["status"]="GEOMETRY_CANDIDATES_READY" if not manifest["missing_geometry_references"] else "REFERENCE_GAPS_REMAIN"
        path=refs/"reference_manifest.json";path.write_text(json.dumps(manifest,indent=2))
        pictures=[(n,refs/e["path"],e.get("format_pose_candidate_pass")) for n,e in manifest["cells"].items()]
        if pictures:
            sheet=Image.new("RGB",(512*min(4,len(pictures)),544*((len(pictures)+3)//4)),(25,25,25));draw=ImageDraw.Draw(sheet)
            for i,(n,p,ok) in enumerate(pictures):
                img=Image.open(p).convert("RGB");img.thumbnail((512,512));x=i%4*512;y=i//4*544;sheet.paste(img,(x,y));draw.text((x+8,y+514),n+" / pose proxy "+str(ok),fill="white")
            sheet.save(refs/"ai_reference_review.jpg",quality=94)
        audit["references"]=manifest;save()
        preview=os.environ.get("FACE_PARTIAL_RENDER_REVIEW")=="1"
        audit["preview_only"]=preview
        if (manifest["missing_geometry_references"] or manifest["missing_hair_views"]) and not (preview and valid("bald_front")):
            audit["status"]="REFERENCE_QUALITY_HOLD";audit["stages"]["blender"]={"status":"BLOCKED","reason":"Required candidate not accepted; no fallback to distorted single-image mesh"};save();return 2
        if not preview:
            audit["status"]="FOUR_VIEW_HULL_REQUIRED";audit["stages"]["blender"]={"status":"BLOCKED","reason":"P314 production must reconstruct from four actual silhouette masks; legacy front/one-side fit is review-only and cannot consume all four contours yet"};save();return 2
        if deadline-time.monotonic()<180:
            audit["status"]="CHECKPOINT_SAVED_DEADLINE";audit["stages"]["blender"]={"status":"DEFERRED","reason":"Insufficient remaining shared time"};save();return 2
        tools=Path(__file__).resolve().parent
        def stage(name,cmd):
            audit["stages"][name]={"status":"RUNNING"};save()
            rem=deadline-time.monotonic()
            if rem<20:raise TimeoutError("shared 30-minute production deadline")
            log=out/(name+".log")
            with log.open("w") as f:
                proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                try:rc=proc.wait(timeout=rem-10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                    rc=124
            audit["stages"][name]={"status":"EXECUTED" if rc==0 else "FAILED","returncode":rc,"log":log.name}
            print(log.read_text(errors="replace")[-12000:],flush=True);save()
            if rc:raise RuntimeError(name+" exit "+str(rc))
        stage("landmarks",[sys.executable,str(tools/"single_source_landmarks.py"),str(src),str(out/"intake")])
        os.environ["FACE_REFERENCE_MANIFEST"]=str(path)
        stage("blender",["xvfb-run","-a","blender","-b","--factory-startup","--python-use-system-env","--python-exit-code","1","--python",str(tools/"blender_single_source_review.py"),"--",str(src),str(out/"intake"),str(out/"review"),cid])
        result=json.loads((out/"review/audit.json").read_text())
        assert result["source_sha256"]==source_hash and result.get("ai_reference_geometry",{}).get("packed_images")
        audit["blender_executed"]=True;audit["result"]=result
        audit["status"]="MODEL_REVIEW_READY_NOT_RELEASE_APPROVED"
        audit["stages"]["final_quality_gate"]={"status":"NOT_PASSED","reason":"AI candidate identity, calibrated four-view comparison, seams and real audio sync remain uncertified"}
        if preview:
            assert (out/"review"/(cid+"_animated_INCOMPLETE.glb")).is_file()
            assert (out/"review/integrated_review.jpg").is_file()
            assert result.get("integration",{}).get("glb_reimported") is True
            audit["status"]="PREVIEW_RENDER_COMPLETE_NOT_RELEASE_APPROVED"
        save();return 0 if preview else 2
    except Exception as e:
        audit["status"]="EXECUTION_FAILED";audit["failure_reason"]=str(e);audit["traceback"]=traceback.format_exc();save();return 1
if __name__=="__main__":sys.exit(main())
