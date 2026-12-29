"""Measure transform endpoints independently on actual neutral mesh.
Pivot controls are tested with an actual rotation because moving the pivot alone
does not alter the surface. Does not certify inter-mesh or posed contacts.
"""
import argparse,json
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,part_field,VER
from numeric_core import directions
def audit(source,master,out):
    m=Model(source);d=json.loads(Path(master).read_text());result={};tests=0
    if d["version"]!=VER:raise ValueError('Wrong master version')
    for k,s in d["part_controls"].items():
        p=d["part_frames"][s["part"]];n=p["mesh"];v=m.v[n];t=m.t[n]
        old,oa=m.raw[n];valid=oa>5e-11
        vals=[];op=s["operation"];ax=s["axis"]
        for f in (-1.,1.,.5,.01):
            settings={x:np.zeros(3) for x in ("translate","rotate","scale","pivot")}
            settings[op][ax]=s["max"]*f
            if op=="pivot":
                settings["rotate"][(ax+1)%3]=3.
                unchanged=part_field(m,p,{**settings,"pivot":np.zeros(3)})
            else:unchanged=0.
            q=part_field(m,p,settings);nc,na=directions(t,v+q)
            ratio=float((na[valid]/oa[valid]).min()) if valid.any() else 1.
            rev=int(((old[valid]*nc[valid]).sum(1)<0).sum())
            move=float(np.max(np.linalg.norm(q-unchanged,axis=1)))
            vals.append({"value":float(s["max"]*f),"area":ratio,"reversed":rev,"max_delta_mm":move*1000.})
            tests+=1
        result[k]={"passed":all(x["area"]>=.32 and x["reversed"]==0 and x["max_delta_mm"]>1e-5 for x in vals),"samples":vals}
    r={"total":len(result),"passed":sum(x["passed"] for x in result.values()),"failed":[k for k,v in result.items() if not v["passed"]],"tests":tests,"results":result,"scope":"individual neutral endpoints and compound pivot+rotation, no interaction or posed safety certification","approved":False}
    Path(out).write_text(json.dumps(r,separators=(",",":")));return {k:v for k,v in r.items() if k!="results"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","master","output"):p.add_argument(k)
    a=p.parse_args();print(json.dumps(audit(a.source,a.master,a.output)))
