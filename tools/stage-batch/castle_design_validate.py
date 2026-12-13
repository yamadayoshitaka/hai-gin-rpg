import json
from pathlib import Path
def intersects(a,b):
    return min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0])>1e-6 and min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])>1e-6
def validate(s):
    w,d=s["footprint"];errors=[]
    for f in s["floors"]:
        zones=[(r["id"],r["rect"]) for r in f["rooms"]]+[("void",v) for v in f.get("voids",[])]+[("stair",t["rect"]) for t in s["stairs"] if t["from"]<=f["z"]<=t["to"]]
        for i,(name,a) in enumerate(zones):
            x,y,u,v=a
            if min(x,y)<0 or min(u,v)<=0 or x+u>w or y+v>d:errors.append([name,"outside"])
            for other,b in zones[:i]:
                if intersects(a,b):errors.append([f["z"],name,other,"overlap"])
    return errors
if __name__=="__main__":
    s=json.loads(Path("assets/stage-source/castle-grand-hall-design.json").read_text())
    errors=validate(s);print(json.dumps({"errors":errors},indent=2))
    raise SystemExit(bool(errors))
