"""Fit missing and excess silhouette locally, retaining facial detail."""
import numpy as np
import cv2
import scipy.sparse as sp
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from regression import project

def fit_regions(obj, views, out):
    mesh=obj.data
    x=np.array([tuple(v.co) for v in mesh.vertices],float)
    lo=x.min(0); span=np.maximum(np.ptp(x,axis=0),1e-8)
    q=(x-lo)/span
    edges=np.array([tuple(e.vertices) for e in mesh.edges])
    a=sp.csr_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(x),len(x)))
    deg=np.maximum(np.asarray(a.sum(1)).ravel(),1)
    regions={"crown":q[:,2]>.75,"rear":(q[:,1]>.62)&(q[:,2]>.35),"temple":(abs(q[:,0]-.5)>.25)&(q[:,2]>.55),"forehead":(q[:,1]<.45)&(q[:,2]>.60),"jaw":(q[:,2]>.10)&(q[:,2]<.40)&(q[:,1]<.65),"neck":q[:,2]<.20}
    refs={}
    for name,v in views.items():
        if name in ("top","bottom"): continue
        m=v.get("raw_mask",v["mask"])>0
        ratio=min(1.,1024/max(m.shape))
        m=cv2.resize(m.astype(np.uint8),(round(m.shape[1]*ratio),round(m.shape[0]*ratio)),interpolation=cv2.INTER_NEAREST)>0
        p=v["projection"]*ratio; scale=np.linalg.norm(p[0,:3])
        sdf=gaussian_filter((distance_transform_edt(m)-distance_transform_edt(~m))/scale,max(1,scale*.001))
        gy,gx=np.gradient(sdf)
        refs[name]=(m,p,sdf,gx,gy)
    def measure(save=False):
        result={}
        for name,(m,p,sdf,gx,gy) in refs.items():
            pred=project([obj],p,m.shape)>0
            uv=x@p[:,:3].T+p[:,3]
            result[name]={}
            for region,ids in regions.items():
                pts=uv[ids]
                if not len(pts): continue
                l=np.maximum(np.floor(pts.min(0)).astype(int),0); h=np.minimum(np.ceil(pts.max(0)).astype(int)+1,[m.shape[1],m.shape[0]])
                if np.any(h<=l): continue
                sl=np.s_[l[1]:h[1],l[0]:h[0]]
                r=m[sl]; t=pred[sl]; union=np.count_nonzero(r|t)
                if not union: continue
                result[name][region]={"iou":float(np.count_nonzero(r&t)/union),"missing":int(np.count_nonzero(r&~t)),"excess":int(np.count_nonzero(t&~r))}
                if save:
                    img=np.full((*r.shape,3),235,np.uint8); img[r&t]=170; img[r&~t]=[255,80,40]; img[t&~r]=[40,40,255]
                    cv2.imwrite(str(out/f"region_{name}_{region}.jpg"),img)
        return result
    before=measure()
    history=[]
    for region,mask in regions.items():
        ids=np.flatnonzero(mask)
        if not len(ids): continue
        base=x.copy()
        contour_trees={}
        for iteration in range(20):
            force=np.zeros((len(ids),3)); weights=np.zeros(len(ids))
            for name,(m,p,sdf,gx,gy) in refs.items():
                uv=x@p[:,:3].T+p[:,3]
                # Identify actual projected contour vertices using rasterized silhouette.
                if iteration%5==0:
                    pred=project([obj],p,m.shape)>0
                    border=pred & ~cv2.erode(pred.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
                    yy,xx=np.nonzero(border)
                    contour_trees[name]=cKDTree(np.column_stack((xx,yy))) if len(xx) else None
                tree=contour_trees.get(name)
                if tree is None: continue
                dist,_=tree.query(uv[ids])
                active=dist<2.5
                ij=[uv[ids,1],uv[ids,0]]
                d=map_coordinates(sdf,ij,order=1,mode="nearest")
                g=np.stack([map_coordinates(gx,ij,order=1,mode="nearest"),map_coordinates(gy,ij,order=1,mode="nearest")],1)@p[:,:3]
                active|=d<0
                force[active]+=-np.clip(d[active],-.003,.003)[:,None]*g[active]/np.maximum(np.linalg.norm(g[active],axis=1)[:,None],1e-9)
                weights+=active
            lap=(a[ids]@x)/deg[ids,None]-x[ids]
            step=.45*force/np.maximum(weights[:,None],1)+.15*lap
            x[ids]+=step
            delta=x[ids]-base[ids]; x[ids]=base[ids]+delta*np.minimum(1,.012/np.maximum(np.linalg.norm(delta,axis=1),1e-9))[:,None]
            mesh.vertices.foreach_set("co",x.astype(np.float32).ravel()); mesh.update()
            if np.max(np.linalg.norm(step,axis=1))<.00002: break
        after=measure()
        old=[v[region]["iou"] for v in before.values() if region in v]
        new=[v[region]["iou"] for v in after.values() if region in v]
        accepted=bool(old and len(old)==len(new) and np.mean(new)>np.mean(old) and min(new)>=min(old)-.005)
        history.append({"region":region,"accepted":accepted,"before":old,"after":new})
        if accepted: before=after
        else:
            x=base; mesh.vertices.foreach_set("co",x.astype(np.float32).ravel()); mesh.update()
    final=measure(True)
    return {"method":"regional_bidirectional_contour_fit","history":history,"regions":final,"target_met":bool(final and all(v["iou"]>=.95 for r in final.values() for v in r.values())),"verified":False}
