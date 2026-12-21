"""Candidate compound collision plan; no implicit whole-assembly collider."""
import math
from assembly_physics import transform
import numpy as np
def run(structure,spec):
    if structure["status"]!="candidate": raise ValueError("candidate required")
    parts={p["id"]:p for p in structure["parts"]}
    assemblies={a["id"]:a for a in structure["assemblies"]}
    shapes=[]; warnings=[]
    def walk(aid,t,path,stack):
        if aid in stack: raise ValueError("cyclic ASSY")
        for c in assemblies[aid]["children"]:
            u=t@transform(c); key=path+[c["instanceId"]]
            if c["kind"]=="ASSY": walk(c["refId"],u,key,stack|{aid}); continue
            if c["kind"]!="PART": raise ValueError("invalid kind")
            p=parts[c["refId"]]; rule=spec.get("parts",{}).get(p["id"],{})
            kind=rule.get("shape","box")
            if kind not in ("box","convex","mesh","none"): raise ValueError("invalid collision shape")
            motion=rule.get("motion","dynamic")
            if motion not in ("static","dynamic","kinematic"): raise ValueError("invalid motion")
            if kind=="mesh" and motion!="static": raise ValueError("mesh requires static body")
            if kind=="none":
                if not rule.get("reason"): raise ValueError("disabled collider requires reason")
                continue
            size=p["size"]
            if len(size)!=3 or any(not math.isfinite(v) or v<=0 for v in size): raise ValueError("invalid size")
            if kind=="box": warnings.append({"path":key,"reason":"box approximation; verify openings and curved surfaces"})
            else: warnings.append({"path":key,"reason":"geometry extraction required"})
            shapes.append({"path":key,"partId":p["id"],"shape":kind,"motion":motion,
                "localSizeM":size,"rootTransform":u.tolist(),"materialId":p["materialId"],
                "geometryReady":kind=="box","breakable":rule.get("breakable",False)})
    walk(structure["rootAssemblyId"],np.eye(4),[],set())
    return {"status":"candidate","objectId":structure["objectId"],"coordinate":"root ASSY Z-up",
            "colliders":shapes,"warnings":warnings,"review_required":True}
