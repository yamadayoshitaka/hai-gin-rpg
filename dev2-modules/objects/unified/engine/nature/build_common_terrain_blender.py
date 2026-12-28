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

def surface_material(albedo,normal,roughness):
    mat=bpy.data.materials.new('terrain_pbr')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    for path,channel in [(albedo,'Base Color'),(normal,'Normal'),(roughness,'Roughness')]:
        if not path: continue
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(Path(path).resolve()),check_existing=True)
        if channel!='Base Color': tex.image.colorspace_settings.name='Non-Color'
        if channel=='Normal':
            node=nodes.new('ShaderNodeNormalMap')
            links.new(tex.outputs['Color'],node.inputs['Color'])
            links.new(node.outputs['Normal'],shader.inputs[channel])
        else: links.new(tex.outputs['Color'],shader.inputs[channel])
    return mat

def foundation(heights):
    v=[(0,0,heights[0]),(4,0,heights[1]),(4,4,heights[2]),(0,4,heights[3])]
    bottom=min(heights)-1
    v += [(x,y,bottom) for x,y,z in v]
    return mesh('foundation_boundary_only',v,[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(7,6,5,4)])

def grass(count,seed,heights):
    rng=random.Random(seed)
    verts=[]; faces=[]
    for _ in range(count):
        x,y=rng.uniform(0,4),rng.uniform(0,4)
        h,w=rng.uniform(.08,.32),rng.uniform(.012,.035)
        u,v=x/4,y/4
        z=heights[0]+u*(heights[1]-heights[0])+v*(heights[2]-heights[1]) if u>=v else heights[0]+u*(heights[2]-heights[3])+v*(heights[3]-heights[0])
        a=rng.uniform(0,math.tau)
        dx,dy=math.cos(a)*w,math.sin(a)*w
        i=len(verts)
        verts.extend([(x-dx,y-dy,0),(x+dx,y+dy,0),(x+dx*.5,y+dy*.5,h*.6),(x-dx*.5,y-dy*.5,h*.6),(x+.05,y+.02,h)])
        verts[-5:]=[(vx,vy,vz+z) for vx,vy,vz in verts[-5:]]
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
    p.add_argument('--albedo')
    p.add_argument('--normal')
    p.add_argument('--roughness')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not all(math.isfinite(h) for h in args.corners): raise ValueError('nonfinite heights')
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    results={'status':'candidate','approved':False,'placementReady':False,'assets':{}}
    ground=base(args.corners)
    if args.albedo:
        ground.data.materials.append(surface_material(args.albedo,args.normal,args.roughness))
    results['assets']['COMMON_TERRAIN_BASE_V1']=export(ground,out/'terrain-base.glb')
    results['assets']['COMMON_TERRAIN_BOUNDARY_V1']=export(foundation(args.corners),out/'terrain-boundary.glb')
    for angle in (0,15,30,60):
        rise=4*math.tan(math.radians(angle))
        results['assets'][f'TERRAIN_GRADE_{angle}']=export(base([0,rise,rise,0]),out/f'grade-{angle}.glb')
    cliff=mesh('vertical_cliff',[(0,0,0),(0,4,0),(0,4,4),(0,0,4)],[(0,1,2,3)])
    results['assets']['TERRAIN_GRADE_90']=export(cliff,out/'grade-90.glb')
    results['surfaceInputs']={'albedo':bool(args.albedo),'normal':bool(args.normal),'roughness':bool(args.roughness)}
    results['boundaryPolicy']='outer boundaries only; omit shared internal faces'
    for lod,count in [('near',2400),('mid',600),('far',100)]:
        results['assets']['GRASS_VEGETATION_V1_'+lod]=export(grass(count,42,args.corners),out/f'grass-{lod}.glb')
    (out/'candidate-manifest.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__': main()
