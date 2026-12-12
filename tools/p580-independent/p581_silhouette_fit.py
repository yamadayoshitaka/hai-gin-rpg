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
        # Evaluate the entire projected volume, not just the fitted bounds.
        ratio=min(1.,512/max(m.shape))
        shape=(round(m.shape[1]*ratio),round(m.shape[0]*ratio))
        ref=cv2.resize(m.astype(np.uint8),shape,interpolation=cv2.INTER_NEAREST)>0
        uv=np.rint((q*scale+origin)*ratio).astype(np.int32)
        pred=np.zeros(ref.shape,np.uint8)
        valid=(uv[:,0]>=0)&(uv[:,0]<shape[0])&(uv[:,1]>=0)&(uv[:,1]<shape[1])
        uv=uv[valid]
        pred[uv[:,1],uv[:,0]]=1
        step=max(1,int(np.ceil(scale*ratio*max(abs(a[1]-a[0]) for a in axes))))
        pred=cv2.morphologyEx(pred,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*step+1,2*step+1)))
        iou=float(np.count_nonzero((pred>0)&ref)/max(1,np.count_nonzero((pred>0)|ref)))
        results.append({"id":c["id"],"direction":c["direction"],"origin":origin.tolist(),"scale":scale,"silhouette_iou":iou,"verified":False})
    return {"passed":False,"candidates":results,"reason":"Silhouette candidates require independent anatomical and nonconvex validation"}
