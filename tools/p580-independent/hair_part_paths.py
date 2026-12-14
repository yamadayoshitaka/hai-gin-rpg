"""Measure isolated source part paths without character-specific colour rules."""
import cv2,numpy as np,json
from pathlib import Path
from scipy.ndimage import gaussian_filter1d
from skimage.morphology import skeletonize
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

def measure_parts(cells,root):
    root=Path(root); result={}
    for c in cells:
        if c["group"]!="hair" or c.get("geometry_reference"): continue
        m=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        if m is None or not m.any(): continue
        s=min(1.,512/max(m.shape)); m=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)>0
        sk=skeletonize(m); points=np.argwhere(sk)
        if len(points)<3: continue
        ids={tuple(p):i for i,p in enumerate(points)}; rows=[]; cols=[]; weights=[]
        for i,(y,x) in enumerate(points):
            for dy,dx in ((0,1),(1,0),(1,1),(1,-1)):
                j=ids.get((y+dy,x+dx))
                if j is not None: rows.extend((i,j)); cols.extend((j,i)); weights.extend((np.hypot(dx,dy),)*2)
        graph=csr_matrix((weights,(rows,cols)),shape=(len(points),len(points)))
        dist=dijkstra(graph,indices=0); start=int(np.argmax(np.where(np.isfinite(dist),dist,-1)))
        dist,prev=dijkstra(graph,indices=start,return_predecessors=True); end=int(np.argmax(np.where(np.isfinite(dist),dist,-1)))
        path=[end]
        while path[-1]!=start:
            j=int(prev[path[-1]])
            if j<0: break
            path.append(j)
        xy=points[path][:,::-1].astype(float)
        if xy[0,1]>xy[-1,1]: xy=xy[::-1]
        if len(xy)<3: continue
        widths=2*cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)[xy[:,1].astype(int),xy[:,0].astype(int)]
        xy=gaussian_filter1d(xy,2,axis=0)
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        if arc[-1]<=0: continue
        t=np.linspace(0,arc[-1],48)
        curve=np.stack([np.interp(t,arc,xy[:,i]) for i in range(2)],axis=1)
        width=np.interp(t,arc,widths)
        result[c["id"]]={"path_px":(curve/s).tolist(),"width_px":(width/s).tolist(),"length_px":float(arc[-1]/s),"root_tip_verified":False,"semantic_source":"registered_slot","image_scale":s}
    out=root/"hair_measurement"; out.mkdir(exist_ok=True)
    (out/"part_paths.json").write_text(json.dumps(result,indent=2))
    return result
