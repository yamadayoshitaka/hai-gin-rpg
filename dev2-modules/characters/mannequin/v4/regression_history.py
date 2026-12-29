"""Track known image histories without user JSON input. Exact SHA identity.
Repository receipts are durable; a different worker must synchronize the
latest receipt before resuming. Never silently restart a completed image.
"""
import json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load_prior(source_hash,base_hash,root=ROOT):
    root=Path(root)
    ledger=root/"image-regression-ledger.json"
    registered=json.loads(ledger.read_text()) if ledger.is_file() else {}
    existing=registered.get(source_hash,{})
    count=int(existing.get("completed_rounds",0))
    if count>=5:raise ValueError("Image already consumed five scored rounds; no restart")
    matching=[]
    for path in sorted(root.glob("image*-fit-evidence.json")):
        record=json.loads(path.read_text())
        if record.get("source_sha256")!=source_hash:continue
        n=record.get("cumulative_rounds")
        if not isinstance(n,int) or not 1<=n<=5:raise ValueError("Invalid image history round count")
        matching.append((n,path,record))
    if not matching:
        if count:raise ValueError("Previously used image has no resumable receipt")
        return None
    n,_,record=max(matching,key=lambda x:x[0])
    if n<count or n>=5:raise ValueError("Missing or exhausted cumulative history")
    if record.get("v3_common_sha256",record.get("base_sha256"))!=base_hash:
        raise ValueError("Resume base SHA mismatch; verify equivalent installed base before resuming")
    rounds=record.get("rounds")
    if not isinstance(rounds,list) or len(rounds)!=n or [x.get("round") for x in rounds]!=list(range(1,n+1)):
        raise ValueError("Invalid cumulative history records")
    for r in rounds:
        if not isinstance(r.get("trials"),list) or len(r["trials"])>100:raise ValueError("Invalid historical candidate count")
    params=record.get("best_params_internal",{}).get("values")
    if not isinstance(params,dict):raise ValueError("Missing prior best profile")
    return {"rounds":copy.deepcopy(rounds),"best_values":params,"cumulative_rounds":n}
