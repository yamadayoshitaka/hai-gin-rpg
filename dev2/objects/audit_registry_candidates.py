"""DEV2 full candidate inventory: read-only; does not grant approvals."""
import json, os, hashlib, struct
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
        file=(root/p) if p else None
        exists=bool(file and file.is_file())
        valid=False
        digest_ok=False
        if exists:
            with file.open("rb") as stream: header=stream.read(12)
            valid=(len(header)==12 and header[:4]==b"glTF" and struct.unpack("<I",header[4:8])[0]==2 and struct.unpack("<I",header[8:12])[0]==file.stat().st_size)
            expected=info.get("sha256")
            digest_ok=bool(expected and hashlib.sha256(file.read_bytes()).hexdigest()==expected)
        checks[level]={"path":p,"exists":exists,"validGLBHeader":valid,"sha256MatchesRegistry":digest_ok}
    rows.append({"id":x.get("id"),"category":x.get("categoryId"),"parallelDomain":domain(x),"status":x.get("status"),
                 "approved":x.get("approved") is True,"registrationReady":x.get("registrationReady") is True,
                 "active":x.get("active") is True,"lod":checks,
                 "allLodFilesExist":all(v["exists"] for v in checks.values()),
                 "allLodHeadersValid":all(v["validGLBHeader"] for v in checks.values()),
                 "allLodHashesMatch":all(v["sha256MatchesRegistry"] for v in checks.values()),
                 "visualApprovalVerified":False,"placementAllowed":False})
summary={"total":len(rows),"categories":dict(Counter(x["category"] for x in rows)),
         "parallelDomains":dict(Counter(x["parallelDomain"] for x in rows)),
         "approvedFlags":sum(x["approved"] for x in rows),
         "registrationReadyFlags":sum(x["registrationReady"] for x in rows),
         "allLodFilesExist":sum(x["allLodFilesExist"] for x in rows),
         "allLodHeadersValid":sum(x["allLodHeadersValid"] for x in rows),
         "allLodHashesMatch":sum(x["allLodHashesMatch"] for x in rows),
         "visualApprovalVerified":0,"placementAllowed":0,
         "note":"File presence is not GLB validity, realism, approval or 2D placement."}
(out/"report.json").write_text(json.dumps({"summary":summary,"candidates":rows},ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False))
