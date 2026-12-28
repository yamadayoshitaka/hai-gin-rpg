"""Generate independent terrain base and grass geometry candidates. Blender CLI."""
import bpy
import math
import random
import argparse
import sys
import json
import hashlib
from pathlib import Path

def mesh(name, verts, faces):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    o=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(o)
    return o

def export(o,path):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True)
    return {'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def base(heights):
    # Blender Z-up; glTF exporter converts to Y-up. Shared corners supplied by terrain authority.
    v=[(0,0,heights[0]),(4,0,heights[1]),(4,4,heights[2]),(0,4,heights[3])]
    o=mesh('terrain_surface',(v),[(0,1,2),(0,2,3)])
    uv=o.data.uv_layers.new()
    for loop in o.data.loops:
        x,y,_=v[loop.vertex_index]
        uv.data[loop.index].uv=(x/4,y/4)
    return o

def grass(count,seed):
    rng=random.Random(seed)
    verts=[]; faces=[]
    for _ in range(count):
        x,y=rng.uniform(0,4),rng.uniform(0,4)
        h,w=rng.uniform(.08,.32),rng.uniform(.012,.035)
        a=rng.uniform(0,math.tau)
        dx,dy=math.cos(a)*w,math.sin(a)*w
        i=len(verts)
        verts.extend([(x-dx,y-dy,0),(x+dx,y+dy,0),(x+dx*.5,y+dy*.5,h*.6),(x-dx*.5,y-dy*.5,h*.6),(x+.05,y+.02,h)])
        faces.extend([(i,i+1,i+2,i+3),(i+3,i+2,i+4)])
    o=mesh('grass_geometry',verts,faces)
    mat=bpy.data.materials.new('grass_candidate')
    mat.diffuse_color=(.12,.29,.045,1)
    o.data.materials.append(mat)
    return o

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--corners',nargs=4,type=float,default=[0,0,0,0])
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not all(math.isfinite(h) for h in args.corners): raise ValueError('nonfinite heights')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    results={'status':'candidate','approved':False,'placementReady':False,'assets':{}}
    results['assets']['COMMON_TERRAIN_BASE_V1']=export(base(args.corners),out/'terrain-base.glb')
    for lod,count in [('near',2400),('mid',600),('far',100)]:
        results['assets']['GRASS_VEGETATION_V1_'+lod]=export(grass(count,42),out/f'grass-{lod}.glb')
    (out/'candidate-manifest.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__': main()
