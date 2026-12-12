import numpy as np
from scipy.optimize import least_squares
from calibration import calibrate
from common_registration import register

def fit(records):
    rows=[r for r in records if len(r["anchors"])>=4]
    front=next((r for r in rows if r["group"]=="bald" and r["direction"]=="front"),None)
    if front is None or len({r["direction"] for r in rows})<3:
        return {"calibration_gate":False,"reason":"Insufficient independent facial directions"}
    names=sorted(n for n in front["anchors"] if sum(n in r["anchors"] for r in rows)>=2)
    if len(names)<4: return {"calibration_gate":False,"reason":"Insufficient shared anchors"}
    index={n:i for i,n in enumerate(names)}
    uv=np.array([front["anchors"][n] for n in names])
    center=uv.mean(0); scale=max(np.ptp(uv,axis=0))/.14
    xyz=np.column_stack(((uv[:,0]-center[0])/scale,np.zeros(len(names)),-(uv[:,1]-center[1])/scale))
    rows=[front]+[r for r in rows if r is not front]
    matrices=[calibrate(r["direction"],[0,0],1)[0][:,:3] for r in rows]
    initial=[]
    for r in rows[1:]:
        a=np.array(list(r["anchors"].values()))
        initial.extend([np.log(max(np.ptp(a,axis=0))/.14),*a.mean(0)])
    def residual(v):
        points=v[:3*len(names)].reshape(-1,3); params=v[3*len(names):].reshape(-1,3)
        errors=[]
        for i,r in enumerate(rows):
            sc,origin=(scale,center) if i==0 else (np.exp(np.clip(params[i-1,0],0,20)),params[i-1,1:])
            for n,p in r["anchors"].items():
                if n in index: errors.extend((sc*matrices[i]@points[index[n]]+origin-np.array(p))/sc)
        errors.append(points[:,1].mean())
        return errors
    result=least_squares(residual,np.r_[xyz.ravel(),initial],loss="soft_l1",f_scale=.002,max_nfev=150)
    world=dict(zip(names,result.x[:3*len(names)].reshape(-1,3).tolist()))
    fits=[]
    for r in rows:
        try:
            f=register(r["direction"],r["anchors"],world)
            fits.append({"id":r["id"],"group":r["group"],"direction":r["direction"],"origin":f["origin"],"scale":f["scale"],"error":f["max_relative_error"],"passed":f["calibration_gate"]})
        except ValueError as e: fits.append({"id":r["id"],"passed":False,"reason":str(e)})
    return {"world_anchors":world,"fits":fits,"solver_converged":bool(result.success),"facial_fit_gate":bool(result.success and all(f["passed"] for f in fits)),"calibration_gate":False,"reason":"Hair and hidden directions require independent registration; fit residual is not held-out validation"}
