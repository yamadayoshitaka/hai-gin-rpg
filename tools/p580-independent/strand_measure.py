"""Experimental measured ribbon paths; no legacy hair mesh."""
import numpy as np
from scipy.ndimage import distance_transform_edt

def measure_locks(headvol, axes, views):
    # Trace meridians on the measured head, extending only into supported hair pixels.
    xyz=np.argwhere(headvol)
    cloud=np.column_stack([axes[i][xyz[:,i]] for i in range(3)])
    center=np.median(cloud,axis=0)
    records=[]
    for k,phi in enumerate(np.linspace(0,2*np.pi,48,endpoint=False)):
        radial=np.array([np.cos(phi),np.sin(phi),0.])
        points=[]; widths=[]; normals=[]
        for theta in np.linspace(.12,2.15,40):
            normal=radial*np.sin(theta)+np.array([0.,0.,np.cos(theta)])
            rel=cloud-center
            along=rel@normal
            perp=np.linalg.norm(rel-along[:,None]*normal,axis=1)
            near=along[(perp<.008)&(along>0)]
            if not len(near): continue
            root=center+normal*(near.max()+.002)
            supported=[]
            for offset in np.linspace(0,.035,18):
                q=root+normal*offset
                votes=[]
                for v in views.values():
                    uv=np.rint(v["projection"][:,:3]@q+v["projection"][:,3]).astype(int)
                    x,y=uv; m=v["mask"]
                    votes.append(0<=x<m.shape[1] and 0<=y<m.shape[0] and m[y,x]>0)
                if np.mean(votes)>=.65: supported.append(q)
            if not supported:
                if len(points)>=3: break
                points=[]; widths=[]; normals=[]; continue
            points.append(supported[-1].tolist())
            widths.append(float(max(.002,.014*np.sin(theta))))
            normals.append(normal.tolist())
        if len(points)>=3:
            widths[-1]*=.35
            records.append(dict(name="Lock_%02d"%k,points=points,widths=widths,normals=normals))
    if not records: raise ValueError("No supported ribbon paths")
    return records
