"""36 source-coordinate micro-patches, fixed-length normal samples, actual render review."""
import numpy as np
from scipy.spatial import cKDTree
from p334_local_retopology import coords

def patch_ids(v,lo,hi,center):
    z=np.clip((v[:,2]-lo)/max(hi-lo,1e-8),0,.999999)
    theta=np.arctan2(v[:,0]-center[0],-(v[:,1]-center[1]))
    angular=np.floor(((theta+np.pi/6)%(2*np.pi))/(np.pi/3)).astype(int)
    return np.floor(z*6).astype(int)*6+angular

def names():
    return [a+"_"+b for a in ("neck_base","upper_neck","jaw_chin","mouth_cheek","eye_temple","forehead_crown") for b in ("front","left_front","left_rear","rear","right_rear","right_front")]

def setup(me):
    v=coords(me);lo,hi=float(v[:,2].min()),float(v[:,2].max())
    mid=v[(v[:,2]>lo+.35*(hi-lo))&(v[:,2]<lo+.75*(hi-lo))]
    center=np.median(mid[:,:2],axis=0)
    # Compare normal jumps at the same physical separation on both coarse and fine meshes.
    probes=v[::3].copy();ids=patch_ids(probes,lo,hi,center)
    k=cKDTree(probes);dist,idx=k.query(probes,k=min(20,len(probes)))
    ref=0.026*(hi-lo)
    j=np.argmin(abs(dist[:,1:]-ref),axis=1)+1
    pair=idx[np.arange(len(probes)),j]
    return lo,hi,center,probes,ids,pair

def stats(me,frame,delta):
    lo,hi,center,probes,ids,pair=frame
    v=coords(me);labels=patch_ids(v,lo,hi,center)
    ns=np.array([tuple(q.normal) for q in me.vertices])
    near=cKDTree(v).query(probes,k=1)[1]
    a=ns[near];b=a[pair]
    jump=np.arccos(np.clip(np.sum(a*b,axis=1),-1,1))
    mag=np.linalg.norm(delta(v),axis=1)
    areas=[[] for _ in range(36)]
    for f in me.polygons:
        c=np.array(tuple(f.center))[None,:]
        i=int(patch_ids(c,lo,hi,center)[0]);areas[i].append(float(f.area))
    out=[]
    for i,n in enumerate(names()):
        sel=labels==i;probe=ids==i
        out.append({"id":i,"name":n,"vertices":int(sel.sum()),"face_count":len(areas[i]),
                    "median_face_area":float(np.median(areas[i])) if areas[i] else 0.,
                    "residual_rms":float(np.sqrt(np.mean(mag[sel]**2))) if sel.any() else 0.,
                    "normal_jump_rms":float(np.sqrt(np.mean(jump[probe]**2))) if probe.any() else 0.})
    return out

def roi_scores(v,frame,patch,refs,masks):
    lo,hi,center,*_=frame
    pts=v[patch_ids(v,lo,hi,center)==patch];out=[]
    if len(pts)==0:return out
    for c,actual in zip(refs,masks):
        h,w=actual.shape
        u=c["cx"]+c["ppu"]*(pts@c["right"]);y=c["top"]+c["ppu"]*(2-pts[:,2])-.5
        x0=max(0,int(np.floor(u.min()))-2);x1=min(w,int(np.ceil(u.max()))+3)
        y0=max(0,int(np.floor(y.min()))-2);y1=min(h,int(np.ceil(y.max()))+3)
        if x1<=x0 or y1<=y0:continue
        src=c["mask"][y0:y1,x0:x1];dst=actual[y0:y1,x0:x1]
        union=int((src|dst).sum());iou=float((src&dst).sum()/max(1,union))
        if union:out.append({"view":c["name"],"roi":[x0,y0,x1,y1],"iou":iou,"error_pixels":int((src^dst).sum())})
    return out
