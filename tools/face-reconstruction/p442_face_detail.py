"""Local geometry refinement before final source camera registration.
Preserve relative shape-key deltas. Do not claim recovered native detail."""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.spatial import cKDTree
import bpy

def apply(skin,A):
    m=skin.data;keys=list(m.shape_keys.key_blocks)
    def coords(data):
        x=np.empty(len(data)*3,np.float32);data.foreach_get("co",x);return x.reshape(-1,3)
    allv=[coords(k.data) for k in keys];v=allv[0].astype(float);x,y,z=v.T
    e=np.array([tuple(q.vertices) for q in m.edges],int)
    a=np.r_[e[:,0],e[:,1]];b=np.r_[e[:,1],e[:,0]]
    w=1/np.maximum(np.linalg.norm(v[a]-v[b],axis=1),.001)
    g=coo_matrix((w,(a,b)),shape=(len(v),len(v))).tocsr()
    g=diags(1/np.maximum(np.asarray(g.sum(axis=1)).ravel(),1e-9))@g
    # Side of eye, temple, ear surface and cervical ridges. Central
    # expressive features stay protected; ear fold geometry gets a
    # small rather than zero correction.
    side=np.clip((abs(x)-.065)/.11,0,1)
    temple=side*np.exp(-.5*((z-.59)/.10)**2)
    neck=np.exp(-.5*((z-.19)/.12)**2)
    weight=np.maximum(temple,neck)*np.clip((z-.02)/.05,0,1)
    protected=np.zeros(len(v),bool);ear=np.zeros(len(v),bool)
    for vg in skin.vertex_groups:
        n=vg.name.lower()
        if not any(s in n for s in ("ear","lip","mouth","eye","lid","nose")):continue
        ids=[p.index for p in m.vertices if any(t.group==vg.index and t.weight>.5 for t in p.groups)]
        if "ear" in n:ear[ids]=True
        else:protected[ids]=True
    weight[ear]*=.32;weight[protected]=0
    m.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in m.loop_triangles])
    es=np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1)
    eu,cnt=np.unique(es,axis=0,return_counts=True);pin=np.zeros(len(v),bool);pin[np.unique(eu[cnt!=2])]=True
    pin|=(g@pin.astype(float))>0;weight[pin]=0
    t0=v[tri];n0=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]);valid=np.linalg.norm(n0,axis=1)>1e-9
    q=v.copy();best=v.copy()
    # 1200 small updates in place of 120 coarse updates. Bounded
    # smoothing plus shrinkage compensation, no topology change.
    for i in range(1200):
        q+=.075*weight[:,None]*(g@q-q)
        if i%2==1:q-=.041*weight[:,None]*(g@q-q)
        d=q-v;mag=np.linalg.norm(d,axis=1);q=v+d*np.minimum(1,.014/np.maximum(mag,1e-9))[:,None]
        if (i+1)%120==0:
            tt=q[tri];nn=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0])
            if np.mean(np.sum(nn[valid]*n0[valid],axis=1)<0)<.001:best=q.copy()
    d=best-v
    for k,b in zip(keys,allv):k.data.foreach_set("co",np.asarray(b+d,np.float32).ravel())
    m.update();skin.update_tag();bpy.context.view_layer.update()
    A["p442_face_local"]={"updates":1200,"previous_updates":120,"max_displacement":float(np.linalg.norm(d,axis=1).max()),"shape_keys_preserved":True,"native_accuracy_claim":False}
