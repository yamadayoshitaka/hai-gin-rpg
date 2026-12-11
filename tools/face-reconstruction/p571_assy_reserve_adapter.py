"""P571: repair the precise two rays found by P570 only after assembly.
Preserve texture planting, original ray set, eye checks, and sway.
Build static, source-traced locks before rigging; verify them individually.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)
s=(ROOT/"p564_hair_bundles.py").read_text()
s=change(s,'pending0=remaining_rays()\nnear_ids=[]','''pending0=remaining_rays()
# P570 post-assembly rays: frame 1 right oblique and frame 11 right
# profile, respectively. Index positions are reproducible only for
# exactly the same target grid and character; fail if it has changed.
assert os.environ["CHARACTER"]=="asshi" and len(targets)==78057
assy_failed_ids=[39487,44608]
assert targets[39487][5]=="right_45" and targets[44608][5]=="right"
pending0=list(dict.fromkeys(pending0+assy_failed_ids))
near_ids=[]
for j in assy_failed_ids:
    origin=np.asarray(targets[j][0]);view=targets[j][5]
    for i,row in enumerate(targets):
        if row[5]==view and np.linalg.norm(np.asarray(row[0])-origin)<.012*H:near_ids.append(i)
near_ids=list(dict.fromkeys(near_ids+assy_failed_ids))''')
s=change(s,'todo=list(dict.fromkeys(pending+(near_ids if attempt==0 else [])))','todo=list(dict.fromkeys(pending+(pending0+near_ids if attempt==0 else [])))')
s=change(s,'result={"revision":"P570"','result={"revision":"P571"')
s=change(s,'"eye_safety_rays":len(eye_rays)','"eye_safety_rays":len(eye_rays),"previous_assy_failed_ray_ids":assy_failed_ids,"reserve_candidates":len(near_ids)')
save("p564_hair_bundles.py",s)
print("P571_ASSY_RESERVE_READY",flush=True)
