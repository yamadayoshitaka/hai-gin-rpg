"""Explicit game simulation rates; no inferred combustion properties."""
import math
def nonnegative(v):
    if type(v) not in (int,float) or not math.isfinite(v) or v<0: raise ValueError("invalid rate or time")
    return v
def fraction(v):
    if nonnegative(v)>1: raise ValueError("invalid fraction")
    return v
def run(materials,collision,spec,previous,dt_seconds,ignitions=()):
    if any(x["status"]!="candidate" or x["objectId"]!=collision["objectId"] for x in (materials,)):
        raise ValueError("matching candidates required")
    dt=nonnegative(dt_seconds)
    master={m["id"]:m for m in materials["materials"]}
    paths={tuple(c["path"]):c for c in collision["colliders"]}
    old={tuple(p["path"]):p for p in previous}
    ignite={tuple(p) for p in ignitions}
    if not old.keys()<=paths.keys() or not ignite<=paths.keys(): raise ValueError("unknown instance")
    result=[]; warnings=[]; events=[]
    for path,c in paths.items():
        physical=master[c["materialId"]]["physical"]
        rule=spec.get(c["materialId"],{})
        p=old.get(path,{})
        burn=fraction(p.get("burnFraction",0)); soot=fraction(p.get("sootFraction",0))
        age=nonnegative(p.get("ageSeconds",0))+dt
        wear=fraction(p.get("wearFraction",0))
        burning=bool(p.get("burning",False) or path in ignite) and physical.get("flammable") is True and burn<1
        if burning:
            if "burnPerSecond" not in rule or "sootPerSecond" not in rule:
                warnings.append({"path":list(path),"reason":"missing fire simulation rates"})
            else:
                burn=min(1,burn+nonnegative(rule["burnPerSecond"])*dt)
                soot=min(1,soot+nonnegative(rule["sootPerSecond"])*dt)
        if "wearPerYear" in rule:
            wear=min(1,wear+nonnegative(rule["wearPerYear"])*dt/31557600)
        else: warnings.append({"path":list(path),"reason":"missing aging rate"})
        if burn>=1 and p.get("burnFraction",0)<1:
            events.append({"path":list(path),"event":"burn_collapse_candidate"})
        result.append({"path":list(path),"burning":burning and burn<1,"burnFraction":burn,
            "sootFraction":soot,"ageSeconds":age,"wearFraction":wear,
            "remainingDurabilityFactor":(1-burn)*(1-wear),"rateProvenance":rule.get("provenance","unspecified")})
    return {"status":"candidate","objectId":collision["objectId"],"parts":result,
        "events":events,"warnings":warnings,"review_required":True}
