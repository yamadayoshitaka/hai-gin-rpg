"""DEV2 full candidate inventory: read-only; does not grant approvals."""
import json, os
from pathlib import Path
from collections import Counter
root=Path.cwd()
items=json.loads((root/"dev2-modules/objects/registry.json").read_text())["items"]
out=Path(os.environ.get("RUNNER_TEMP","/tmp"))/"dev2-registry-audit"
out.mkdir(parents=True,exist_ok=True)
rows=[]
def domain(x):
    ident=x.get("id","")
    if ident in ("NATURE_OAK_THICKET_BRANCHING_V2","FIELD_GUARDRAIL_HEWN_MODULAR_V2"): return "priority"
    if any(k in ident for k in ("TREE","GRASS","FLOWER","FORESTFLOOR","SHRUB")): return "vegetation"
    if any(k in ident for k in ("ROAD","GUARDRAIL","RIVER","WATERFALL","SHALLOWS","ROCK")): return "road_water"
    return "terrain"

for x in items:
    lod=x.get("candidateLodModels") or {}
    checks={}
    for level in ("near","mid","far"):
        info=lod.get(level) or {}
        p=info.get("repoPath")
        checks[level]={"path":p,"exists":bool(p and (root/p).is_file())}
    rows.append({"id":x.get("id"),"category":x.get("categoryId"),"parallelDomain":domain(x),"status":x.get("status"),
                 "approved":x.get("approved") is True,"registrationReady":x.get("registrationReady") is True,
                 "active":x.get("active") is True,"lod":checks,
                 "allLodFilesExist":all(v["exists"] for v in checks.values()),
                 "visualApprovalVerified":False,"placementAllowed":False})
summary={"total":len(rows),"categories":dict(Counter(x["category"] for x in rows)),
         "parallelDomains":dict(Counter(x["parallelDomain"] for x in rows)),
         "approvedFlags":sum(x["approved"] for x in rows),
         "registrationReadyFlags":sum(x["registrationReady"] for x in rows),
         "allLodFilesExist":sum(x["allLodFilesExist"] for x in rows),
         "visualApprovalVerified":0,"placementAllowed":0,
         "note":"File presence is not GLB validity, realism, approval or 2D placement."}
(out/"report.json").write_text(json.dumps({"summary":summary,"candidates":rows},ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False))
