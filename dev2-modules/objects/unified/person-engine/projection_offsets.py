"""Convert reviewed image residuals to minimum-norm 3D offsets."""
import numpy as np

def offsets(record,source,projection,max_shift_native):
    if record.get("identityReviewed") is not True or projection.get("reviewed") is not True:
        raise ValueError("identity and projection review required")
    if not np.isfinite(max_shift_native) or max_shift_native<=0:
        raise ValueError("invalid displacement limit")
    matrix=np.asarray(projection["rows"],float)
    if matrix.shape!=(2,4) or not np.isfinite(matrix).all() or np.linalg.matrix_rank(matrix[:,:3])!=2:
        raise ValueError("invalid projection")
    inverse=np.linalg.pinv(matrix[:,:3])
    result={}
    for a in record["anchors"]:
        if a.get("reviewed") is not True: continue
        key=str(a["sourceVertex"])
        if key in result: raise ValueError("duplicate vertex")
        xyz=np.asarray(source["coordinates"][key],float)
        residual=np.asarray(a["pixel"],float)-matrix@np.r_[xyz,1.]
        delta=inverse@residual
        norm=np.linalg.norm(delta)
        if not np.isfinite(norm): raise ValueError("nonfinite displacement")
        if norm>max_shift_native: delta*=max_shift_native/norm
        result[key]={"region":a["region"],"delta":delta.tolist(),"residualPx":float(np.linalg.norm(residual))}
    return {"offsets":result,"reviewRequired":True,"depthInferred":False}
