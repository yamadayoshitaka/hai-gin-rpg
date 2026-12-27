import bpy,sys,json
from pathlib import Path
from mathutils import Vector
base=Path(sys.argv[sys.argv.index('--')+1]).resolve();out=Path(sys.argv[sys.argv.index('--')+2]).resolve();out.mkdir(exist_ok=True,parents=True)
for level in ['near','mid','far']:
 for view,pos in [('front',(2.4,-3.4,1.75)),('rear',(-2.6,3.1,1.8))]:
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(base/(level+'.glb')))
  scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.render.film_transparent=True;scene.world=bpy.data.worlds.new('alpha mask');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
  bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.56))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=1.9;scene.camera=cam
  scene.render.resolution_x=384;scene.render.resolution_y=288;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.filepath=str(out/(level+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
