#!/usr/bin/env python3
"""Create a UV-addressable six-face GLB; gameplay layers are JSON sidecars."""
import argparse, json, math
from pathlib import Path
import numpy as np
import trimesh
def build(w=4,d=4,h=1):
    if not all(math.isfinite(v) and v>0 for v in (w,d,h)): raise ValueError("invalid dimensions")
    x,z=w/2,d/2
    faces={
      "top":[[-x,0,-z],[x,0,-z],[x,0,z],[-x,0,z]],
      "front":[[-x,-h,z],[x,-h,z],[x,0,z],[-x,0,z]],
      "right":[[x,-h,z],[x,-h,-z],[x,0,-z],[x,0,z]],
      "back":[[x,-h,-z],[-x,-h,-z],[-x,0,-z],[x,0,-z]],
      "left":[[-x,-h,-z],[-x,-h,z],[-x,0,z],[-x,0,-z]],
      "bottom":[[-x,-h,z],[x,-h,z],[x,-h,-z],[-x,-h,-z]]}
    scene=trimesh.Scene()
    for name,points in faces.items():
        winding=[[0,2,1],[0,3,2]] if name in ('top','front','back','bottom') else [[0,1,2],[0,2,3]]
        mesh=trimesh.Trimesh(vertices=points,faces=winding,process=False)
        mesh.visual=trimesh.visual.TextureVisuals(uv=np.array([[0,0],[1,0],[1,1],[0,1]],float))
        scene.add_geometry(mesh,geom_name="face_"+name,node_name="face_"+name)
    return scene
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for key,default in (("width",4),("depth",4),("height",1)): ap.add_argument("--"+key,type=float,default=default)
    ap.add_argument("--output",required=True); a=ap.parse_args()
    scene=build(a.width,a.depth,a.height)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    scene.export(a.output,file_type="glb")
    loaded=trimesh.load(a.output,force="scene")
    assert len(loaded.geometry)==6 and all(len(m.visual.uv)==4 for m in loaded.geometry.values())
    expected={'top':(0,1,0),'front':(0,0,1),'right':(1,0,0),'back':(0,0,-1),'left':(-1,0,0),'bottom':(0,-1,0)}
    for name,normal in expected.items():
        assert np.dot(loaded.geometry['face_'+name].face_normals[0],normal)>0.99, 'inward face: '+name
    print(json.dumps({"faces":list(loaded.geometry),"bounds":loaded.bounds.tolist()}))
