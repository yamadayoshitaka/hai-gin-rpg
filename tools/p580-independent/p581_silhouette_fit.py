import numpy as np
import cv2
from scipy.optimize import least_squares
from calibration import calibrate
from masks import head_silhouette

def fit_hidden(cells,facial):
    views=[]
    known={f["id"]:f for f in facial.get("fits",[]) if f.get("passed")}
    for c in cells:
        if c["group"]!="bald" or not c.get("geometry_reference"): continue
        rgb=cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)
        try: mask,_=head_silhouette(rgb)
        except ValueError: continue
        mask=np.asarray(mask)>0
        y,x=np.where(mask)
        if not len(x): continue
        f=known.get(c["id"])
        views.append((c,mask,f))
    fixed=[v for v in views if v[2]]
    if not facial.get("facial_fit_gate") or len({v[0]["direction"] for v in fixed})<3: return {"passed":False,"reason":"Three verified facial projections required","fixed_ids":[v[0]["id"] for v in fixed],"facial_fit":facial}
    # Shared volume is bounded by the calibrated source silhouettes.
    from source_measure import measured_bounds
    refs=[]
    for c,m,f in fixed:
        p,d=calibrate(c["direction"],f["origin"],f["scale"])
        refs.append({"mask":m,"projection":p,"camera_direction":d})
    try: bounds=measured_bounds(refs)
    except Exception as e: return {"passed":False,"reason":str(e)}
    axes=[np.linspace(lo,hi,96) for lo,hi in bounds]
    xyz=np.stack(np.meshgrid(*axes,indexing="ij"),-1).reshape(-1,3)
    for v in refs:
        p=v["projection"]; m=v["mask"]
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(int)
        ok=(uv[:,0]>=0)&(uv[:,0]<m.shape[1])&(uv[:,1]>=0)&(uv[:,1]<m.shape[0])
        keep=np.zeros(len(xyz),bool); keep[ok]=m[uv[ok,1],uv[ok,0]]
        xyz=xyz[keep]
    if not len(xyz): return {"passed":False,"reason":"Empty common volume"}
    results=[]
    for c,m,f in views:
        if f: continue
        p,_=calibrate(c["direction"],[0,0],1)
        q=xyz@p[:,:3].T
        y,x=np.where(m)
        target=np.array([x.min(),y.min(),x.max(),y.max()],float)
        lo=q.min(0); hi=q.max(0)
        scale=float(np.dot(hi-lo,target[2:]-target[:2])/max(np.dot(hi-lo,hi-lo),1e-12))
        if scale<=0: continue
        origin=(target[:2]+target[2:])/2-scale*(lo+hi)/2
        # Optimize camera against dense projected occupancy at increasing resolutions.
        from scipy.optimize import minimize
        q=np.unique(np.round(q,5),axis=0)
        initial_scale=scale
        initial_origin=origin.copy()
        history=[]
        for limit in (256,512,1024):
            ratio=min(1.,limit/max(m.shape))
            shape=(round(m.shape[1]*ratio),round(m.shape[0]*ratio))
            ref=cv2.resize(m.astype(np.uint8),shape,interpolation=cv2.INTER_NEAREST)>0
            def score(params):
                sc=initial_scale*np.exp(params[0])
                org=initial_origin+np.asarray(params[1:])*max(m.shape)
                uv=np.rint((q*sc+org)*ratio).astype(np.int32)
                valid=(uv[:,0]>=0)&(uv[:,0]<shape[0])&(uv[:,1]>=0)&(uv[:,1]<shape[1])
                uv=uv[valid]
                pred=np.zeros(ref.shape,np.uint8)
                pred[uv[:,1],uv[:,0]]=1
                step=max(1,int(np.ceil(sc*ratio*max(abs(a[1]-a[0]) for a in axes))))
                kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*step+1,2*step+1))
                pred=cv2.morphologyEx(pred,cv2.MORPH_CLOSE,kernel)>0
                return float(np.count_nonzero(pred&ref)/max(1,np.count_nonzero(pred|ref)))
            start=np.r_[np.log(scale/initial_scale),(origin-initial_origin)/max(m.shape)]
            opt=minimize(lambda p:1-score(p),start,method="Powell",bounds=[(-.35,.35),(-.15,.15),(-.15,.15)],options={"maxiter":12,"maxfev":100,"xtol":.0001})
            best=opt.x if score(opt.x)>=score(start) else start
            scale=float(initial_scale*np.exp(best[0]))
            origin=initial_origin+best[1:]*max(m.shape)
            iou=score(best)
            history.append({"resolution":limit,"iou":iou,"evaluations":int(opt.nfev)})
        results.append({"id":c["id"],"direction":c["direction"],"origin":origin.tolist(),"scale":scale,"silhouette_iou":iou,"optimization":history,"verified":False})
    # Reconstruct from all available original silhouettes, not just facial views.
    from pathlib import Path
    from geometry import carve,surface
    from regression import evaluate
    import bpy
    candidates={f["id"]:f for f in results}
    calibrated={}
    for c,m,f in views:
        f=f or candidates.get(c["id"])
        if not f: continue
        p,d=calibrate(c["direction"],f["origin"],f["scale"])
        calibrated[c["direction"]]={"mask":m.astype(np.uint8)*255,"projection":p,"direction":d}
    out=Path(cells[0]["processed_file"]).parent/"joint_head_review"
    out.mkdir(exist_ok=True)
    bounds=measured_bounds(list(calibrated.values()))
    occupancy,grid=carve([(v['mask'],v['projection']) for v in calibrated.values()],bounds,resolution=192)
    if not np.any(occupancy):
        return {"passed":False,"candidates":results,"reason":"All-view intersection empty"}
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    obj=surface("Joint_head_review_only",occupancy,grid)
    baseline=evaluate([obj],calibrated,out/"baseline")
    from joint_recovery import recover
    restored,history=recover(occupancy,grid,calibrated)
    if history:
        candidate=surface("Recovered_head_review_only",restored,grid)
        trial=evaluate([candidate],calibrated)
        if all(trial[k]["iou"]>=baseline[k]["iou"] for k in baseline) and any(trial[k]["iou"]>baseline[k]["iou"] for k in baseline):
            bpy.data.objects.remove(obj,do_unlink=True)
            obj=candidate
        else:
            bpy.data.objects.remove(candidate,do_unlink=True)
    report=evaluate([obj],calibrated,out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"head_review.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review.glb"),export_format="GLB")
    return {"passed":False,"candidates":results,"joint_shape_scores":report,"baseline_scores":baseline,"recovery_history":history,"reason":"Review-only geometry; independent validation pending"}
