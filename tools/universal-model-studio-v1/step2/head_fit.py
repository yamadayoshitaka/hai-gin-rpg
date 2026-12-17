"""Convert calibrated, semantically matched dimensions into master scale ratios."""
import math
from head_master_bridge import prepare

MAP={"head_width":("skull",0),"head_depth":("skull",1),"head_height":("skull",2),"neck_width":("neck",0),"eye_width":("eye_left",0),"eye_height":("eye_left",2),"lip_width":("lip_upper",0),"hair_length":("back_hair",2)}
# Additional controls require explicit, semantically matched measurements.
# Do not infer lip volume or hair volume from a bounding box.
EXTRA=("eye_spacing","nose_projection","lip_volume","hair_volume")
def fit(master,target,baseline):
    ratios={};missing=[]
    for param,(part,axis) in MAP.items():
        a=target.get(part,{}).get("dimensions_xyz_m",[None]*3)[axis]
        b=baseline.get(part,{}).get("dimensions_xyz_m",[None]*3)[axis]
        if a is None or b is None:
            missing.append(param);continue
        if not all(math.isfinite(x) and x>0 for x in (a,b)):raise ValueError("invalid dimension")
        ratios[param]=master["params"][param]*a/b
    for param in EXTRA:
        a=target.get("fit_measurements",{}).get(param)
        b=baseline.get("fit_measurements",{}).get(param)
        if a is None or b is None:
            missing.append(param);continue
        if not all(isinstance(v,dict) for v in (a,b)):
            raise ValueError("measurement metadata required: "+param)
        expected_unit="m3" if param.endswith("volume") else "m"
        if a.get("unit")!=expected_unit or b.get("unit")!=expected_unit or not a.get("method") or a.get("method")!=b.get("method"):
            raise ValueError("incompatible measurement: "+param)
        x,y=a.get("value"),b.get("value")
        if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in (x,y)):
            raise ValueError("invalid measurement: "+param)
        ratios[param]=master["params"][param]*(x/y)**(1/3 if expected_unit=="m3" else 1)
    config,audit=prepare(master,ratios)
    audit["missing_parameters"]=missing
    audit["fit_complete"]=not missing and audit["ready"]
    audit["requires_matching_semantic_regions"]=True
    return config,audit
