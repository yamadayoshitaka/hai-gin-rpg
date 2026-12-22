"""Diagnostic only: never approve inferred anchors."""
import numpy as np

def evaluate(record,source):
    anchors=record["anchors"]
    x=np.asarray([source["coordinates"][str(a["sourceVertex"])]+[1] for a in anchors],float)
    y=np.asarray([a["pixel"] for a in anchors],float)
    if len(x)<8 or not np.isfinite(x).all() or not np.isfinite(y).all():
        return {"status":"insufficient","reviewRequired":True}
    errors=[]
    for i in range(len(x)):
        keep=np.arange(len(x))!=i
        fit,_,rank,_=np.linalg.lstsq(x[keep],y[keep],rcond=None)
        if rank<4: return {"status":"degenerate","reviewRequired":True}
        errors.append(float(np.linalg.norm(x[i]@fit-y[i])))
    fit,_,_,_=np.linalg.lstsq(x,y,rcond=None)
    return {"status":"diagnostic","rows":fit.T.tolist(),"heldOutRmsePx":float(np.sqrt(np.mean(np.square(errors)))),"maxErrorPx":max(errors),"anchorCount":len(x),"reviewed":False,"reviewRequired":True}
