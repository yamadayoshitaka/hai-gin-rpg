"""Explicit candidate durability; missing strength is never invented."""
import math
def value(record,key):
    v=record.get(key)
    if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<=0):
        raise ValueError("invalid "+key)
    return v
def run(structure,materials,collision,spec):
    if any(x["status"]!="candidate" or x["objectId"]!=structure["objectId"] for x in (structure,materials,collision)):
        raise ValueError("matching candidates required")
    master={m["id"]:m for m in materials["materials"]}
    paths={tuple(c["path"]):c for c in collision["colliders"]}
    parts=[]; joints=[]; warnings=[]; ids=set()
    for path,c in paths.items():
        physical=master[c["materialId"]]["physical"]
        rule=spec.get("parts",{}).get(c["partId"],{})
        energy=value(rule,"failureEnergyJ")
        stress=value(physical,"failureStressPa")
        if c["breakable"] and (energy is None or stress is None):
            warnings.append({"path":list(path),"reason":"missing failure energy or material strength"})
        parts.append({"path":list(path),"breakable":c["breakable"],"failureEnergyJ":energy,
            "failureStressPa":stress,"provenance":rule.get("provenance","unspecified"),
            "materialProvenance":physical.get("valuesStatus","unknown")})
    for j in spec.get("joints",[]):
        jid=j["id"]; a=tuple(j["a"]); b=tuple(j["b"])
        if jid in ids or a==b or a not in paths or b not in paths: raise ValueError("invalid joint")
        ids.add(jid)
        force=value(j,"failureForceN"); torque=value(j,"failureTorqueNm")
        if force is None or torque is None: warnings.append({"jointId":jid,"reason":"missing joint strength"})
        joints.append({"id":jid,"a":list(a),"b":list(b),"failureForceN":force,
            "failureTorqueNm":torque,"provenance":j.get("provenance","unspecified")})
    return {"status":"candidate","objectId":structure["objectId"],"parts":parts,"joints":joints,
        "warnings":warnings,"strengthReady":not warnings,"review_required":True}
