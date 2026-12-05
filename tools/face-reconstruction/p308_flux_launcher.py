"""Resolve one registered source using the shared batch, then run the benchmark.
No silent shell glob/empty array failures. Retain stage evidence.
"""
import sys,os,subprocess,time,json,traceback
from pathlib import Path
from p298_batch import resolve,valid_id
def main():
    out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    audit={"status":"STARTED","stage":"source_resolution","paid_api_calls":0}
    def save():
        audit["elapsed_seconds"]=round(time.monotonic()-started,2)
        (out/"launch_audit.json").write_text(json.dumps(audit,indent=2))
        print("P308 LAUNCH",json.dumps(audit),flush=True)
    save()
    try:
        cid=valid_id(sys.argv[1]);src=resolve(cid,"generate")
        audit.update(character=cid,source=str(src),source_bytes=src.stat().st_size,stage="landmarks");save()
        tools=Path(__file__).resolve().parent
        deadline=min(started+1800,time.monotonic()+max(0,float(os.environ.get("FACE_DEADLINE_EPOCH",time.time()+1800))-time.time()))
        if deadline-time.monotonic()<120:raise TimeoutError("shared production deadline exhausted before inference")
        os.environ["FACE_DEADLINE_MONOTONIC"]=str(deadline)
        subprocess.run([sys.executable,str(tools/"single_source_landmarks.py"),str(src),str(out/"intake")],check=True,timeout=120)
        audit["stage"]="flux_benchmark";save()
        subprocess.run([sys.executable,str(tools/"p307_flux_reference_benchmark.py"),str(src),str(out/"intake/intake.json"),str(out/"generated_references"),"--character",cid,"--cli",sys.argv[3]],check=True,timeout=max(1,deadline-time.monotonic()))
        audit["status"]="BENCHMARK_EXECUTED";save()
        return 0
    except Exception as exc:
        audit.update(status="FAILED",failure_reason=str(exc),traceback=traceback.format_exc());save()
        return 1
if __name__=="__main__":sys.exit(main())
