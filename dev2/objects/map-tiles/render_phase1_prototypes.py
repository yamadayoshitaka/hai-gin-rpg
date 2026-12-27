#!/usr/bin/env python3
"""Render unapproved geometry prototype evidence. Never approve or mutate registry."""
import argparse,json,math
from pathlib import Path
import bpy
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--input',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args(__import__('sys').argv[__import__('sys').argv.index('--')+1:])
manifest=json.loads((args.input/'manifest.json').read_text())
args.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=320;scene.render.resolution_y=240;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new('Phase1GeometryEvidenceWorld')
scene.world.color=(0.13,0.13,0.13)
bpy.ops.object.light_add(type='AREA',location=(0,0,7))
light=bpy.context.object;light.data.energy=950;light.data.shape='DISK';light.data.size=6
bpy.ops.object.camera_add(location=(5,-7,5))
camera=bpy.context.object
direction=Vector((0,0,0))-camera.location
camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
scene.camera=camera
evidence=[]
for item in manifest['items']:
    cid=item['candidateId']
    bpy.ops.object.select_all(action='DESELECT')
    for obj in list(bpy.data.objects):
        if obj.type=='MESH':
            bpy.data.objects.remove(obj,do_unlink=True)
    path=args.input/(cid+'_near.glb')
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in scene.objects if o.type=='MESH']
    assert meshes,cid
    for obj in meshes:
        mat=bpy.data.materials.new('UNAPPROVED_GREY_'+cid)
        mat.diffuse_color=(.42,.48,.52,1)
        obj.data.materials.clear();obj.data.materials.append(mat)
    target=args.output/(cid+'_geometry_only.png')
    scene.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    assert target.stat().st_size>1000
    evidence.append({'candidateId':cid,'image':target.name,'geometryOnly':True,'photorealApproved':False,'placementAllowed':False})
(args.output/'evidence.json').write_text(json.dumps({'lane':manifest['lane'],'items':evidence},indent=2)+'\n')
print('RENDERED_UNAPPROVED_GEOMETRY',len(evidence))
