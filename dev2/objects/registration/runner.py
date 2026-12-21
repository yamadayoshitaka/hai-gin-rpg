"""Sequential stage runner; handlers must write only candidate artifacts."""
from pathlib import Path
from checkpoint import fingerprint,artifact,reusable,save,load
from stage_graph import plan
class RetryableError(Exception):pass
def run(stages,handlers,root,checkpoint_path,inputs,implementation,max_attempts=5):
    if not 1<=max_attempts<=5:raise ValueError("attempt limit")
    root=Path(root).resolve()
    state=load(checkpoint_path)
    records=state["stages"]
    current={}
    for stage in plan(stages):
        sid=stage["id"]; deps=stage["dependsOn"]
        if any(current[d]["status"]!="success" for d in deps):
            current[sid]={"status":"blocked","dependencies":deps};records[sid]=current[sid];save(checkpoint_path,state);continue
        dependency={d:current[d]["outputs"] for d in deps}
        key=fingerprint(sid,inputs,dependency,implementation[sid])
        old=records.get(sid)
        if reusable(old,key,root):
            current[sid]=old;continue
        for attempt in range(1,max_attempts+1):
            records[sid]={"status":"running","fingerprint":key,"attempt":attempt};save(checkpoint_path,state)
            try:
                paths=handlers[sid](root,inputs,dependency)
                outputs=[artifact(root,p) for p in paths]
                if not outputs:raise ValueError("no stage artifacts")
                record={"status":"success","fingerprint":key,"attempt":attempt,"outputs":outputs}
                break
            except Exception as e:
                record={"status":"failed","fingerprint":key,"attempt":attempt,"errorType":type(e).__name__,"error":str(e)}
                records[sid]=record;save(checkpoint_path,state)
                if not isinstance(e,RetryableError) or attempt==max_attempts:break
        current[sid]=record;records[sid]=record;save(checkpoint_path,state)
    return {"status":"success" if all(r["status"]=="success" for r in current.values()) else "incomplete","stages":current}
