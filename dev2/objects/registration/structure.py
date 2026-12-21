"""Build a candidate PART/ASSY graph without modifying master data."""
import argparse,json,math,re
from pathlib import Path
REPO=Path(__file__).resolve().parents[3]
def ident(s):
    if not isinstance(s,str) or not re.fullmatch(r"[A-Za-z0-9_-]+",s):
        raise ValueError("invalid ID")
    return s
def vec(v,positive=False):
    if len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or (positive and x<=0) for x in v):
        raise ValueError("invalid vector")
    return v
def run(measurement,spec):
    if measurement.get("status")!="candidate" or not measurement.get("structure_ready"):
        raise ValueError("complete candidate measurement required")
    oid=ident(measurement["objectId"])
    measured={p["id"]:p for p in measurement["parts"]}
    parts={}
    for p in spec["parts"]:
        pid=ident(p["id"])
        if pid in parts: raise ValueError("duplicate PART")
        m=measured[p["measurementId"]]
        size=vec([m["dimensions"][k] for k in ("width","depth","height")],True)
        parts[pid]={"id":pid,"size":size,"materialId":ident(p["materialId"]),
                    "machining":p.get("machining",{}),"process":p.get("process",[]),
                    "measurementId":m["id"],"provenance":m["provenance"],
                    "source":m["source"],"connectors":p.get("connectors",[])}
    assemblies={}
    for a in spec["assemblies"]:
        aid=ident(a["id"])
        if aid in assemblies or aid in parts: raise ValueError("duplicate master ID")
        children=[]; seen=set()
        for c in a["children"]:
            iid=ident(c["instanceId"])
            if iid in seen: raise ValueError("duplicate instance ID")
            seen.add(iid)
            kind=c["kind"]
            if kind not in ("PART","ASSY"): raise ValueError("invalid child kind")
            position=c.get("position")
            if position is None:
                if kind!="PART": raise ValueError("ASSY position required")
                m=measured[c["measurementId"]]
                position=[m["center"][k] for k in ("x","y","z")]
            children.append({"instanceId":iid,"kind":kind,"refId":ident(c["refId"]),
                "position":vec(position),"rotation":vec(c.get("rotation",[0,0,0])),
                "scale":vec(c.get("scale",[1,1,1]),True),
                "connectors":c.get("connectors",[]),
                "transformProvenance":"specified" if "position" in c else "measurement_candidate"})
        if not children: raise ValueError("empty ASSY")
        assemblies[aid]={"id":aid,"children":children}
    def visit(aid,stack):
        if aid in stack: raise ValueError("cyclic ASSY")
        for c in assemblies[aid]["children"]:
            if c["kind"]=="ASSY": visit(c["refId"],stack|{aid})
            elif c["refId"] not in parts: raise ValueError("unknown PART")
    root=ident(spec["rootAssemblyId"])
    for aid in assemblies: visit(aid,set())
    if root not in assemblies: raise ValueError("missing root ASSY")
    return {"status":"candidate","objectId":oid,"unit":"m","axes":"X width, Y rear, Z up",
            "rootAssemblyId":root,"parts":list(parts.values()),"assemblies":list(assemblies.values()),
            "review_required":True}
def save_structure(result, directory):
    """Persist a candidate without approving or overwriting existing data."""
    if result.get("status") != "candidate" or result.get("review_required") is not True:
        raise ValueError("unapproved candidate required")
    oid = ident(result["objectId"])
    out = (Path(directory) / oid / "structure" / "structure.json").resolve()
    if Path(directory).resolve() not in out.parents:
        raise ValueError("invalid output path")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("measurement","specification","output"): p.add_argument(name,type=Path)
    p.add_argument("--persistent-root",type=Path)
    a=p.parse_args(); out=a.output.resolve()
    if (REPO/"work/registration").resolve() not in out.parents: raise ValueError("candidate work directory required")
    result=run(json.loads(a.measurement.read_text()),json.loads(a.specification.read_text()))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)

    if a.persistent_root is not None:
        save_structure(result,a.persistent_root)
