import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args()
rows={}
for f in a.root.rglob("*.json"):
    if f.name not in ("report.json","texture-report.json","vfx-master.json","new-equipment-master.json","jobs.json","studio-catalog.json","source.json"):continue
    try:d=json.loads(f.read_text())
    except Exception as e:d={"error":str(e)}
    if isinstance(d,list):
        statuses={}
        for x in d:
            if isinstance(x,dict):
                k=x.get("status","registered");statuses[k]=statuses.get(k,0)+1
        rows[str(f.relative_to(a.root))]={"count":len(d),"statuses":statuses}
    elif f.name=="report.json":rows[str(f.relative_to(a.root))]={k:v for k,v in d.items() if k!="coverage"}
    elif f.name=="vfx-master.json":rows[str(f.relative_to(a.root))]={"effects":len(d.get("effects",[]))}
    else:rows[str(f.relative_to(a.root))]=d
summary={"lanes":rows,"release":False,"visual_approved":False,"physical_android_fps_verified":False,"note":"Numerical and source regression only; candidate assets not applied to live game."}
(a.root/"integrated-quality-report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
