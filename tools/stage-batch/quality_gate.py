import json
from pathlib import Path
from register_models import inspect
root=Path("stage-output")
rows=[]
for p in sorted(root.glob("*/materials/material-review.glb")):
    m=inspect(p)
    issues=[]
    if not m.get("normal_map_count"):issues.append("missing normal map")
    if m["bytes"]>40*1024*1024:issues.append("mobile payload exceeds provisional 40 MiB budget")
    if m.get("triangles",0)>150000:issues.append("triangle budget exceeded")
    stairs=p.parent.parent/"stair-audit.json"
    if stairs.exists():
        for stair in json.loads(stairs.read_text()):
            if not isinstance(stair,dict) or "dimension_pass" not in stair:issues.append("stair dimension status unverified")
            elif stair["dimension_pass"] is not True:issues.append("stair dimension failure")
    nav=p.parent.parent/"navigation-audit.json"
    navigation=json.loads(nav.read_text()) if nav.exists() else None
    if navigation and any(not x["sampled_centerline_pass"] for x in navigation["stairs"]):issues.append("stair mesh clearance failure")
    rows.append({"asset":p.parent.parent.name,"metrics":m,"issues":issues,"visual_regression":"not_verified","navigation":navigation or "not_verified"})
(root/"quality-gate.json").write_text(json.dumps(rows,indent=2))
print("Quality audit:",len(rows),"assets;",sum(bool(r["issues"]) for r in rows),"with warnings")
if not rows:raise SystemExit(2)
