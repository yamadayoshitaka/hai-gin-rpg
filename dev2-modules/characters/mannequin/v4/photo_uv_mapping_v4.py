"""Create a photo-to-UV mapping using detected portrait landmarks and
explicitly calibrated mannequin UV anchors.

The 3D mesh UV coordinates cannot be inferred from 2D landmarks alone.
Anchor JSON must provide UVs from the actual mannequin topology.
"""
import argparse,json
from pathlib import Path
import numpy as np
from landmarks_v4 import detect,POINTS

def build(photo_points,uv_anchors,triangles):
    names=list(uv_anchors)
    if len(names)<3 or len(set(names))!=len(names):
        raise ValueError("At least three unique calibrated UV anchors required")
    if any(name not in POINTS or name not in photo_points for name in names):
        raise ValueError("Unknown or missing face landmark")
    uv=np.asarray([uv_anchors[name] for name in names],dtype=float)
    if uv.shape!=(len(names),2) or not np.isfinite(uv).all() or np.any((uv<0)|(uv>1)):
        raise ValueError("Invalid normalized UV anchor")
    xy=np.asarray([photo_points[name] for name in names],dtype=float)
    if not np.isfinite(xy).all() or np.any((xy<0)|(xy>1)):
        raise ValueError("Portrait landmarks outside normalized image")
    indices={name:i for i,name in enumerate(names)}
    out=[]
    for tri in triangles:
        if len(tri)!=3 or len(set(tri))!=3 or any(k not in indices for k in tri):
            raise ValueError("Triangle contains missing or repeated anchor")
        ids=[indices[k] for k in tri]
        a=uv[ids]
        area=np.linalg.det(np.column_stack((a,np.ones(3))))
        if abs(area)<1e-7:raise ValueError("Degenerate UV triangle")
        out.append(ids)
    if not out:raise ValueError("No UV triangles")
    return {"correspondences":np.column_stack((xy,uv)).tolist(),
            "triangles":out,"anchor_names":names,
            "approved":False,
            "method":"Detected 2D portrait landmarks + externally verified 3D UV anchors",
            "limitations":["Manual UV calibration required","Self-occlusion not modeled",
                           "Unseen face sides remain procedural"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--photo",type=Path,required=True)
    p.add_argument("--uv-anchors",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    cfg=json.loads(a.uv_anchors.read_text())
    result=build(detect(a.photo),cfg["uv_anchors"],cfg["triangles"])
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2))
    print("calibrated portrait UV mapping generated; not quality-approved")

if __name__=="__main__":main()
