"""Repeatable anatomical close-up / full head renders of actual exported GLBs.
Fixed relative cameras, lighting and exposure across candidates. No reference photo.
"""
import argparse,bpy,sys,math
from pathlib import Path
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
p=argparse.ArgumentParser()
p.add_argument('source');p.add_argument('output');p.add_argument('--focus',choices=('head','face','eyes','mouth','hairline','body'),default='head')
p.add_argument('--yaw',type=float,default=0);p.add_argument('--hide-hair',action='store_true')
p.add_argument('--samples',type=int,default=64);p.add_argument('--threads',type=int,default=3);p.add_argument('--size',type=int,default=1024)
a=p.parse_args(argv);assert 16<=a.samples<=128 and 512<=a.size<=1600
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(Path(a.source).resolve()))
if a.hide_hair:
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith('Hair_'):o.hide_render=True
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
e=[rig.matrix_world@rig.data.bones['eye.'+s].head_local for s in ('L','R')]
center=(e[0]+e[1])/2;ipd=(e[0]-e[1]).length
assert .035<ipd<.085
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=a.samples
scene.cycles.use_denoising=False;scene.cycles.seed=82
scene.render.threads_mode='FIXED';scene.render.threads=a.threads
scene.world.use_nodes=True;nodes=scene.world.node_tree.nodes;links=scene.world.node_tree.links
ambient=nodes['Background'];ambient.inputs[0].default_value=(.10,.10,.10,1);ambient.inputs[1].default_value=.35
dark=nodes.new('ShaderNodeBackground');dark.inputs[0].default_value=(.009,.009,.009,1)
ray=nodes.new('ShaderNodeLightPath');mix=nodes.new('ShaderNodeMixShader')
links.new(ray.outputs['Is Camera Ray'],mix.inputs[0]);links.new(ambient.outputs[0],mix.inputs[1]);links.new(dark.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes['World Output'].inputs['Surface'])
scene.view_settings.view_transform='AgX'
for name,off,power,size in [('key',(-.32,-.50,.38),15,.23),('fill',(.38,-.35,.15),10,.34),('face_softbox',(0,-.72,-.025),3,.50),('rim',(.15,.18,.34),14,.26)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=center+Vector(off);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
focus={'head':(4.64,-.09),'face':(2.80,-.49),'eyes':(2.05,.05),'mouth':(1.65,-1.11),'hairline':(3.0,1.0),'body':(33.,-12.1)}
scale,offset=focus[a.focus]
camdata=bpy.data.cameras.new('AnatomicalReview');cam=bpy.data.objects.new('AnatomicalReview',camdata);scene.collection.objects.link(cam);scene.camera=cam
camdata.type='ORTHO';camdata.ortho_scale=ipd*scale
target=center+Vector((0,0,ipd*offset));yaw=math.radians(a.yaw)
cam.location=(target.x+2*math.sin(yaw),target.y-2*math.cos(yaw),target.z)
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=scene.render.resolution_y=a.size;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(Path(a.output).resolve())
bpy.ops.render.render(write_still=True)
