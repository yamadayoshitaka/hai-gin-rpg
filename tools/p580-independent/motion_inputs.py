"""Derive motion inputs from newly reconstructed meshes, not legacy indices."""
import numpy as np
from recognition import REGIONS

def derive(objects,bundles):
    anchors={}
    for name in objects:
        if name in REGIONS:
            anchors[name]=list(REGIONS[name])
        elif name.startswith("lid_") or name.startswith("lash_"):
            anchors[name]=list(REGIONS["eye_"+name.split("_")[-1]])
        elif name=="head":
            anchors[name]=sorted(set(i for ids in REGIONS.values() for i in ids))
    if not anchors:
        raise ValueError("No expression anchors")
    hair={}
    for name in bundles:
        obj=objects[name]
        coords=np.asarray([tuple(v.co) for v in obj.data.vertices])
        if len(coords)<6 or len(coords)%2:
            raise ValueError("Unexpected ribbon topology: "+name)
        centers=coords.reshape(-1,2,3).mean(axis=1)
        length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
        if length[-1]<=0:
            raise ValueError("Degenerate hair bundle")
        tangent=centers[-1]-centers[0]
        side=np.cross(tangent,[0,0,1])
        if np.linalg.norm(side)<1e-8:
            side=np.cross(tangent,[1,0,0])
        side/=np.linalg.norm(side)
        # Procedural sway, scaled to reconstructed bundle length; not measured animation.
        offsets=np.repeat((length/length[-1])[:,None]**2*side[None,:]*min(.003,length[-1]*.05),2,axis=0)
        hair[name]={"roots":[0,1],"offsets":offsets.tolist(),"provenance":"procedural_geometry_scaled"}
    return anchors,hair
