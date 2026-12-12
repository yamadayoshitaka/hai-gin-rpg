import numpy as np
import cv2
from scipy.ndimage import binary_dilation, generate_binary_structure

def recover(occupancy,axes,views,iterations=24):
    # Evaluate every proposal against all original silhouettes on a common grid.
    refs=[]
    for name,v in views.items():
        m=v["mask"]
        ratio=min(1.,1024/max(m.shape))
        w,h=round(m.shape[1]*ratio),round(m.shape[0]*ratio)
        ref=cv2.resize(m,(w,h),interpolation=cv2.INTER_NEAREST)>0
        refs.append((name,ref,v["projection"]*ratio))
    def pixels(ids,p,shape):
        xyz=np.column_stack([axes[i][ids[:,i]] for i in range(3)])
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(np.int32)
        ok=(uv[:,0]>=0)&(uv[:,0]<shape[1])&(uv[:,1]>=0)&(uv[:,1]<shape[0])
        return uv,ok
    def render(vol):
        ids=np.argwhere(vol & ~__import__('scipy.ndimage',fromlist=['binary_erosion']).binary_erosion(vol))
        result=[]
        for name,ref,p in refs:
            uv,ok=pixels(ids,p,ref.shape)
            a=np.zeros(ref.shape,np.uint8)
            a[uv[ok,1],uv[ok,0]]=1
            step=max(1,int(np.ceil(np.linalg.norm(p[0,:3])*max(abs(x[1]-x[0]) for x in axes))))
            a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*step+1,2*step+1)))>0
            result.append(a)
        return result
    def scores(pred):
        return np.array([np.count_nonzero(a&r)/max(1,np.count_nonzero(a|r)) for a,(_,r,_) in zip(pred,refs)])
    vol=occupancy.copy()
    pred=render(vol); best=scores(pred); history=[]
    for i in range(iterations):
        shell=binary_dilation(vol,structure=generate_binary_structure(3,1))&~vol
        ids=np.argwhere(shell)
        if not len(ids): break
        benefit=np.zeros(len(ids),np.int16); cost=benefit.copy()
        for a,(_,ref,p) in zip(pred,refs):
            uv,ok=pixels(ids,p,ref.shape)
            hit=np.zeros(len(ids),bool); missing=hit.copy()
            hit[ok]=ref[uv[ok,1],uv[ok,0]]
            missing[ok]=hit[ok]&~a[uv[ok,1],uv[ok,0]]
            benefit+=missing
            cost+=~hit
        accepted=False
        for tolerance in (0,1,2):
            selected=ids[(benefit>0)&(cost<=tolerance)&(benefit>cost)]
            if not len(selected): continue
            trial=vol.copy(); trial[tuple(selected.T)]=True
            candidate=render(trial); score=scores(candidate)
            if np.all(score>=best-1e-9) and np.any(score>best+1e-9):
                vol,pred,best=trial,candidate,score
                history.append({"iteration":i+1,"added":len(selected),"scores":dict(zip([r[0] for r in refs],best.tolist()))})
                accepted=True; break
        if not accepted:
            # Split proposals spatially so unrelated conflicting regions cannot veto each other.
            selected=ids[(benefit>cost)&(benefit>0)&(cost<=2)]
            if len(selected):
                mid=np.array(vol.shape)//2
                regions=((selected>=mid)*np.array([1,2,4])).sum(axis=1)
                for region in range(8):
                    local=selected[regions==region]
                    if not len(local): continue
                    trial=vol.copy(); trial[tuple(local.T)]=True
                    candidate=render(trial); score=scores(candidate)
                    if np.all(score>=best-1e-9) and np.any(score>best+1e-9):
                        vol,pred,best=trial,candidate,score
                        history.append({"iteration":i+1,"region":region,"added":len(local),"scores":dict(zip([r[0] for r in refs],best.tolist()))})
                        accepted=True
        if not accepted or min(best)>=.95: break
    return vol,history
