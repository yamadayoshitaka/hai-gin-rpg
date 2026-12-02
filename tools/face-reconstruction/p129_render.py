"""Render the exported GLB in Blender from six orthographic cameras."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];root=Path(a[0]);bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version>=(4,2,0) else 'BLENDER_EEVEE'
scene.render.resolution_x=650;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=95
scene.world=bpy.data.worlds.new('White studio');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.8,.8,.8,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
scene.view_settings.view_transform='Standard'
def area(name,loc,power,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.135))-o.location).to_track_quat('-Z','Y').to_euler()
area('key',(.35,-.4,.55),45,.5);area('fill',(-.35,-.3,.25),25,.45);area('rim',(0,.4,.4),35,.35)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=.39;scene.camera=cam
for variant in ('REVIEW','BALD','HAIR'):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(root/f'Shion_P129_{variant}.glb'))
 objs=set(bpy.data.objects)-before
 for o in objs:
  o.animation_data_clear()
  if o.type=='MESH' and o.data.shape_keys:
   o.data.shape_keys.animation_data_clear()
   for k in o.data.shape_keys.key_blocks:k.value=0
 for deg in (0,-30,30,90,-90,180):
  r=math.radians(deg);cam.location=(.65*math.sin(r),-.65*math.cos(r),.125);cam.rotation_euler=(Vector((0,0,.125))-cam.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(root/f'{variant}_{deg}.jpg');bpy.ops.render.render(write_still=True)
 for o in objs:bpy.data.objects.remove(o,do_unlink=True)
