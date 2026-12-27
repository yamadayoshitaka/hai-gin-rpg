#!/usr/bin/env python3
"""Render actual embedded PBR trial GLBs for human visual review; never approve."""
import argparse,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
p=argparse.ArgumentParser()
p.add_argument('--input',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--lod',choices=['near','mid','far','all'],default='near')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
m=json.loads((a.input/'manifest.json').read_text())
assert m['approved'] is False and m['placementAllowed'] is False
a.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.world=bpy.data.worlds.new('PBRTrialWorld')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=512;scene.render.resolution_y=384;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
bpy.ops.object.light_add(type='AREA',location=(2,-3,7))
light=bpy.context.object;light.data.energy=1200;light.data.size=6
bpy.ops.object.camera_add(location=(5,-7,5))
camera=bpy.context.object
camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera
results=[]
for entry in m['outputs']:
    if a.lod!='all' and entry['lod']!=a.lod:continue
    for ob in list(bpy.data.objects):
        if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
    cid=entry['candidateId']
    bpy.ops.import_scene.gltf(filepath=str(a.input/entry['file']))
    meshes=[o for o in scene.objects if o.type=='MESH']
    assert meshes,cid
    materials=[mat for ob in meshes for mat in ob.data.materials if mat]
    assert materials and any(mat.use_nodes and any(n.type=='TEX_IMAGE' for n in mat.node_tree.nodes) for mat in materials),cid
    target=a.output/(cid+'_pbr_'+entry['lod']+'.png')
    scene.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    assert target.stat().st_size>1000
    results.append({'candidateId':cid,'lod':entry['lod'],'file':target.name,'pbrEmbedded':True,'prototypeGeometry':True,'approved':False,'placementAllowed':False})
(a.output/'manifest.json').write_text(json.dumps({'lane':m['lane'],'sourceAssetId':m.get('sourceAssetId','specialized_geometry_trial'),'items':results,'photorealApproved':False,'approved':False,'placementAllowed':False},indent=2)+'\n')
print('UNAPPROVED_PBR_PREVIEWS',m['lane'],len(results))
