import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1])
for p in sorted(root.glob('*/candidate.glb')):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(p))
 vs=[o.matrix_world@Vector(v) for o in bpy.context.scene.objects if o.type=='MESH' for v in o.bound_box]
 lo=Vector([min(v[i] for v in vs) for i in range(3)]);hi=Vector([max(v[i] for v in vs) for i in range(3)])
 center=(lo+hi)/2;span=max(hi-lo)
 def aim(o,at):o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add(location=center+Vector((1,-1.6,1.2))*span*2);cam=bpy.context.object;aim(cam,center);cam.data.type='ORTHO';cam.data.ortho_scale=span*2.1;bpy.context.scene.camera=cam
 for offset,power,size in [((1,-2,3),600,4),((-1,2,2),350,3)]:
  bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*span);l=bpy.context.object;l.data.energy=power*span**2;l.data.shape='DISK';l.data.size=size*span;aim(l,center)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False
 s.world=bpy.data.worlds.new('World');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.20,.23,.28,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.55
 s.render.resolution_x=480;s.render.resolution_y=360;s.render.resolution_percentage=100;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=82;s.render.filepath=str(p.parent/'preview.jpg');bpy.ops.render.render(write_still=True)
