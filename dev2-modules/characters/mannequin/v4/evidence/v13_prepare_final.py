import json,shutil
from pathlib import Path
from portrait_profile_v13 import Geometry,sha
from portrait_fit_v12 import collision_audit,oral_guard
from portrait_measure_v13 import DenseMeasure
o=Path('out/v13/final');r=Path('out/v13/resume');h=json.loads((r/'best.json').read_text());assert h['rounds_used']==5
old=Path('out/v12/final/SILVER_REIGN_V12_12842_profile_review.glb')
s=Path(h['best_file']);dst=o/'SILVER_REIGN_V13_12842_profile_review.glb';assert not dst.exists();shutil.copyfile(s,dst);assert sha(s)==sha(dst)
g=Geometry(old);v=Geometry(dst).old
safe,co=collision_audit(g,v,o,'final');oral,oa=oral_guard(g,v)
m=DenseMeasure(dst,'out/v13/trace/target_dense.json').measure(detail=True)
assert max(abs(m['visible_iou'][k]-h['metrics']['visible_iou'][k]) for k in m['visible_iou'])<.002
report={'source':str(old),'source_sha256':sha(old),'final_file':str(dst),'sha256':sha(dst),'final_selected_source':str(s),'authorized_rounds_used':5,'completed_rounds':[1,2,3,4,5],'round4_continued_from_saved_derivatives':True,'new_contact_pass':safe,'collision':co,'oral_pass':oral,'oral':oa,'metrics':m,'quality_approved':False}
(o/'final_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if not safe or not oral:raise ValueError('Cumulative audit failed')
