"""Reconstruct a coarse visual hull from orthographic silhouettes in Blender."""
import argparse
import json
import sys
from pathlib import Path
import bpy
import numpy as np

def reconstruct(root, resolution):
    root = Path(root)
    m = json.loads((root/"measurements.json").read_text())
    dims = [m.get(k) for k in ("widthM","depthM","heightM")]
    if any(v is None or not np.isfinite(v) or v<=0 for v in dims):
        raise ValueError("Known positive dimensions required")
    if not 8<=resolution<=96:
        raise ValueError("Resolution outside supported range")
    masks = {}
    for name in ("front","right","back","left"):
        path = root/name/"foreground.png"
        if not path.exists():
            continue
        im = bpy.data.images.load(str(path.resolve()),check_existing=False)
        w,h = im.size
        rgba = np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)
        mask = rgba[:,:,3]>=0.5
        yy,xx = np.where(mask)
        if not len(xx):
            raise ValueError("Empty silhouette")
        masks[name] = mask[yy.min():yy.max()+1,xx.min():xx.max()+1]
        bpy.data.images.remove(im)
    if not {"front","right"} <= masks.keys():
        raise ValueError("Front and right views required")
    n = resolution
    occupied = np.ones((n,n,n),dtype=bool)
    x,y,z = np.indices(occupied.shape)
    for name,mask in masks.items():
        u = {"front":x,"right":y,"back":n-1-x,"left":n-1-y}[name]
        h,w = mask.shape
        occupied &= mask[(z*h//n),(u*w//n)]
    if not occupied.any():
        raise ValueError("Inconsistent silhouettes")
    verts,faces,lookup = [],[],{}
    sides = [((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
    for i,j,k in np.argwhere(occupied):
        for (dx,dy,dz),corners in sides:
            a,b,c=i+dx,j+dy,k+dz
            if 0<=a<n and 0<=b<n and 0<=c<n and occupied[a,b,c]:
                continue
            face=[]
            for u,v,w in corners:
                key=(int(i+u),int(j+v),int(k+w))
                if key not in lookup:
                    lookup[key]=len(verts)
                    verts.append(tuple((key[t]/n-(0.5 if t<2 else 0))*dims[t] for t in range(3)))
                face.append(lookup[key])
            faces.append(face)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh=bpy.data.meshes.new("visual_hull")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new("visual_hull",mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(filepath=str(root/"visual-hull.glb"),export_format="GLB")
    (root/"hull-report.json").write_text(json.dumps({"status":"unvalidated_prototype","resolution":n,"views":list(masks),"faces":len(faces),"reviewRequired":True,"semanticPartsKnown":False},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--resolution",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    reconstruct(a.root,a.resolution)
