"""Calibrate declared part-transform endpoint ranges against actual mesh.
This is registration-time range DESIGN, not runtime request scaling.
Unsupported axes stay explicitly unverified and cannot be exported.
"""
import argparse,json
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,part_field
from numeric_core import directions
def refine(base,master,out,report):
    m=Model(base);d=json.loads(Path(master).read_text());r={}
    for k,s in d["part_controls"].items():
        p=d["part_frames"][s["part"]];n=p["mesh"];v=m.v[n];t=m.t[n];cr,ar=m.raw[n];good=ar>5e-11
        nominal=s["max"];op=s["operation"];ax=s["axis"]; attempts=[]
        for f in (1.,.5,.25,.125,.0625):
            tests=[]
            for z in (-1.,1.,.5,.01):
                q={x:np.zeros(3) for x in ("translate","rotate","scale","pivot")};q[op][ax]=nominal*f*z
                try:
                    if op=="pivot":
                        # A small companion rotation is required to reveal a pivot shift.
                        q["rotate"][(ax+1)%3]=.5
                        origin=part_field(m,p,{**q,"pivot":np.zeros(3)})
                    else:origin=0.
                    change=part_field(m,p,q);nc,na=directions(t,v+change)
                    area=float((na[good]/ar[good]).min()) if good.any() else 1.
                    rev=int(((cr[good]*nc[good]).sum(1)<0).sum())
                    amt=float(np.max(np.linalg.norm(change-origin,axis=1))*1000)
                    tests.append({"area":area,"reversals":rev,"movement_mm":amt,"pass":area>=.32 and rev==0 and amt>1e-6})
                except ValueError as e:tests.append({"pass":False,"reason":str(e)})
            attempts.append({"factor":f,"tests":tests})
            if all(t["pass"] for t in tests):break
        passed=all(t["pass"] for t in tests)
        s["nominal_max"]=nominal;s["range_design_factor"]=f if passed else None
        s["verified"]=passed
        if passed:
            s["max"]=nominal*f;s["min"]=-s["max"];s["step"]=s["max"]*.1
        r[k]={"passed":passed,"attempts":attempts}
    d["audit"]["part_ranges_passed"]=sum(x["passed"] for x in r.values())
    d["audit"]["part_ranges_failed"]=len(r)-d["audit"]["part_ranges_passed"]
    d["audit"]["part_ranges_narrowed"]=sum(s["verified"] and s["range_design_factor"]<1 for s in d["part_controls"].values())
    Path(out).write_text(json.dumps(d,ensure_ascii=False,separators=(",",":")))
    Path(report).write_text(json.dumps(r,separators=(",",":")))
    print(json.dumps(d["audit"],ensure_ascii=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for x in ("base","master","out","report"):p.add_argument(x)
    refine(**vars(p.parse_args()))
