"""Audit independent numeric control samples on the actual common GLB.
Same triangle threshold as apply_numeric; no safety shrink, no quality approval.
Samples do not establish safety for the continuous range or combinations.
"""
import argparse,json,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from audit_anatomy_glb_v4 import glb,read
from numeric_core import directions

def triangle_check(tri, raw, effective):
    cr,ar=directions(tri,raw)
    nc,na=directions(tri,effective)
    ok=ar>5e-11
    if not np.isfinite(effective).all():raise ValueError("Nonfinite effective geometry")
    ratio=float(np.min(na[ok]/ar[ok])) if ok.any() else 1.
    rev=int(np.count_nonzero(np.sum(cr[ok]*nc[ok],axis=1)<0))
    return {"minimum_area_ratio":ratio,"reversed_triangles":rev,"passed":bool(ratio>=.32 and not rev)}

def audit_ranges(path):
    doc,b=glb(path)
    defs=doc["extras"]["v4_numeric_schema"]["controls"]
    meshes={n["name"]:doc["meshes"][n["mesh"]] for n in doc["nodes"] if "mesh" in n}
    bindings=defaultdict(list);rows={};neutral_failures={}
    for k,s in defs.items():
        if s["type"]!="morph":continue
        lo,hi=float(s["min"]),float(s["max"])
        default=float(s["default"])
        if not lo<=default<=hi or not np.isfinite([lo,hi,default]).all():
            raise ValueError("Bad range "+k)
        # Values near neutral as well as the endpoints; test exactly these.
        samples=sorted(set([lo,default+.12*(lo-default),default+.12*(hi-default),hi]))
        rows[k]={"group":s["group"],"nodes":s["nodes"],"samples":{str(x):{"failures":[],
                 "minimum_area_ratio":1.,"reversed_triangles":0} for x in samples}}
        if len(s["targets"])!=2 or not s["nodes"]:raise ValueError("Bad binding "+k)
        for n in s["nodes"]:
            if n not in meshes:raise ValueError("Missing mesh "+n)
            bindings[n].append(k)
    for n,m in meshes.items():
        if n not in bindings:continue
        if len(m["primitives"])!=1:raise ValueError("Unsupported multi-primitive "+n)
        p=m["primitives"][0];names=m["extras"]["targetNames"]
        weights=np.array(m.get("weights",[0.]*len(names)))
        raw=read(doc,b,p["attributes"]["POSITION"]).astype(float)
        tri=read(doc,b,p["indices"]).reshape(-1,3)
        base=raw.copy()
        for j,w in enumerate(weights):
            if w:base+=w*read(doc,b,p["targets"][j]["POSITION"])
        c=triangle_check(tri,raw,base)
        if not c["passed"]:neutral_failures[n]=c
        for k in bindings[n]:
            spec=defs[k];i,j=[names.index(t) for t in spec["targets"]]
            neg,pos=[read(doc,b,p["targets"][a]["POSITION"]).astype(float) for a in (i,j)]
            if not np.isfinite(neg).all() or not np.isfinite(pos).all():raise ValueError("Nonfinite delta "+k)
            for x,row in rows[k]["samples"].items():
                val=float(x)
                q=base+(max(-val,0.)-weights[i])*neg+(max(val,0.)-weights[j])*pos
                c=triangle_check(tri,raw,q)
                row["minimum_area_ratio"]=min(row["minimum_area_ratio"],c["minimum_area_ratio"])
                row["reversed_triangles"]+=c["reversed_triangles"]
                if not c["passed"]:row["failures"].append({"mesh":n,**c})
    bad=[k for k,r in rows.items() if any(s["failures"] for s in r["samples"].values())]
    nominal=[k for k,r in rows.items() if any(s["failures"] for x,s in r["samples"].items() if abs(float(x))<.2)]
    return {"sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),"threshold":.32,
            "morph_controls":len(rows),"non_morph_controls":len(defs)-len(rows),
            "sample_count":sum(len(r["samples"]) for r in rows.values()),"neutral_failures":neutral_failures,
            "controls_with_failed_samples":bad,"controls_with_failed_near_zero_samples":nominal,
            "rows":rows,"all_samples_pass":not (bad or neutral_failures),"approved":False,
            "scope":"sampled individual triangle orientations/area only; no oral, collision, fit or combination certification"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("common");p.add_argument("report",type=Path);a=p.parse_args()
    if a.report.exists() or a.report.resolve()==Path(a.common).resolve():raise ValueError("Use new separate report")
    r=audit_ranges(a.common);a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2))
    print({k:v for k,v in r.items() if k!="rows"})
