"""LOD planning only; no mesh simplification or runtime switching."""
import math
def run(structure,collision,triangle_counts,spec):
    if structure["status"]!="candidate" or collision["status"]!="candidate" or structure["objectId"]!=collision["objectId"]:
        raise ValueError("matching candidates required")
    ratios=spec.get("ratios",[1,.55,.25,.10])
    if not ratios or ratios[0]!=1 or any(not math.isfinite(r) or not 0<r<=1 for r in ratios) or any(a<=b for a,b in zip(ratios,ratios[1:])):
        raise ValueError("invalid LOD ratios")
    parts={p["id"]:p for p in structure["parts"]}
    colliders={tuple(c["path"]):c for c in collision["colliders"]}
    assemblies={a["id"]:a for a in structure["assemblies"]}
    records=[]; groups={}
    def walk(aid,path,stack):
        if aid in stack: raise ValueError("cyclic ASSY")
        for c in assemblies[aid]["children"]:
            key=path+(c["instanceId"],)
            if c["kind"]=="ASSY": walk(c["refId"],key,stack|{aid}); continue
            p=parts[c["refId"]]; n=triangle_counts[p["id"]]
            if type(n)!=int or n<1: raise ValueError("invalid triangle count")
            rule=colliders.get(key,{})
            policy=spec.get("instances",{}).get("/".join(key),{})
            safe=rule.get("motion")=="static" and not rule.get("breakable") and policy.get("immutable") is True and not p.get("connectors") and not policy.get("interactive",True)
            records.append({"path":list(key),"partId":p["id"],"budgets":[max(1,round(n*r)) for r in ratios],"staticBatchEligible":safe})
            if safe: groups.setdefault(p["materialId"],[]).append(list(key))
    walk(structure["rootAssemblyId"],(),set())
    return {"status":"candidate","objectId":structure["objectId"],"ratios":ratios,"instances":records,
        "totalBudgets":[sum(p["budgets"][i] for p in records) for i in range(len(ratios))],
        "staticBatchGroups":[{"materialId":m,"paths":v} for m,v in groups.items() if len(v)>1],
        "preserve":["anchors","material_slots","rig","morph_targets","collision","instance_identity"],
        "device_verified":False,"review_required":True}
