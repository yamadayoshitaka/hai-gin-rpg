import json,sys,shutil
from pathlib import Path
from p586_checkpoint import glb,rig,digest
base,candidate,old_report,new_report,out=map(Path,sys.argv[1:6])
out.mkdir(parents=True,exist_ok=True)
a=json.loads(old_report.read_text())["views"]
b=json.loads(new_report.read_text())["views"]
if set(a)!=set(b) or len(a)!=10: raise ValueError("Ten matching views required")
before={k:float(v["iou"]) for k,v in a.items()}
after={k:float(v["iou"]) for k,v in b.items()}
structure=rig(glb(base))==rig(glb(candidate))
improved=sum(after.values())>sum(before.values())+1e-6
no_regression=all(after[k]>=before[k]-1e-6 for k in before)
accepted=structure and improved and no_regression
chosen=candidate if accepted else base
target=out/"P586_best.glb"
shutil.copyfile(chosen,target)
report={"accepted":accepted,"structure_pass":structure,"improved":improved,"no_view_regression":no_regression,"before":before,"after":after,"selected_sha256":digest(target),"silhouette_gate_pass":all(v>=.95 for v in (after if accepted else before).values()),"visual_quality_verified":False}
(out/"acceptance.json").write_text(json.dumps(report,indent=2))
