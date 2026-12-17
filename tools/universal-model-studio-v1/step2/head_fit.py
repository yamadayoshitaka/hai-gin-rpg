"""Convert calibrated, semantically matched dimensions into master scale ratios."""
import math
from head_master_bridge import prepare

MAP={"head_width":("skull",0),"head_depth":("skull",1),"head_height":("skull",2),"neck_width":("neck",0),"eye_width":("eye_left",0),"eye_height":("eye_left",2),"lip_width":("lip_upper",0),"hair_length":("back_hair",2)}
def fit(master,target,baseline):
    ratios={};missing=[]
    for param,(part,axis) in MAP.items():
        a=target.get(part,{}).get("dimensions_xyz_m",[None]*3)[axis]
        b=baseline.get(part,{}).get("dimensions_xyz_m",[None]*3)[axis]
        if a is None or b is None:
            missing.append(param);continue
        if not all(math.isfinite(x) and x>0 for x in (a,b)):raise ValueError("invalid dimension")
        ratios[param]=master["params"][param]*a/b
    config,audit=prepare(master,ratios)
    audit["missing_parameters"]=missing
    audit["fit_complete"]=not missing and audit["ready"]
    audit["requires_matching_semantic_regions"]=True
    return config,audit
