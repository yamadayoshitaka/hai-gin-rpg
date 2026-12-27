import bpy,sys
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[sys.argv.index('--')+1]);bpy.ops.wm.open_mainfile(filepath=str(p/'mannequin_v4.blend'))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=4;s.world.color=(.23,.23,.23);s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
for name,loc,power,size in [('key',(-2.5,-3.2,4),440,3),('fill',(2,-2.0,2.8),190,2.1),('rim',(1.5,2,3),360,2)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);s.collection.objects.link(cam);s.camera=cam;d.type='ORTHO'
for label,xy,close in [('face_front',(0,-3),True),('face_3quarter',(1.6,-3),True),('front',(0,-5),False),('side',(5,0),False),('back',(0,5),False)]:
 s.render.resolution_x=600 if close else 400;s.render.resolution_y=700 if close else 680;d.ortho_scale=.30 if close else 1.9;target=Vector((0,-.012,1.68*.935)) if close else Vector((0,0,.86));cam.location=(xy[0],xy[1],target.z);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(p/(label+'.png'));bpy.ops.render.render(write_still=True)
# visual isolation of anatomy, omit hair
for o in bpy.data.objects:
 if o.name.startswith('Hair_'):o.hide_render=True
s.render.resolution_x=600;s.render.resolution_y=700;d.ortho_scale=.30;target=Vector((0,-.012,1.68*.935));cam.location=(0,-3,target.z);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(p/'face_anatomy.png');bpy.ops.render.render(write_still=True)
