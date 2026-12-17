"""Prepare a separate head-master assembly configuration; never mutate the source."""
import copy, math
def prepare(master, measurements):
    if master.get("schema")!="silver-reign.head-master.v1":raise ValueError("unsupported master")
    out=copy.deepcopy(master)
    audit={}
    for key,value in measurements.items():
        if key not in out["ranges"]:raise ValueError("unsupported parameter: "+key)
        value=float(value)
        if not math.isfinite(value):raise ValueError("nonfinite parameter")
        lo,hi=out["ranges"][key]
        if not lo<=value<=hi:
            audit[key]={"requested":value,"accepted":False,"reason":"outside master range"}
            continue
        out["params"][key]=value
        audit[key]={"requested":value,"accepted":True}
    out["status"]="candidate_only"
    return out,{"parameters":audit,"ready":all(x["accepted"] for x in audit.values()),"automatic_image_fit_verified":False,"auto_approve":False,"geometry_source":"head-master-v1","voxel_usage":"measurement_only"}
