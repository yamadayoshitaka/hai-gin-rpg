import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);src=src.resolve();out=out.resolve()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(src))
scene=bpy.context.scene;meshes=[o for o in scene.objects if o.type=='MESH'];assert len(meshes)==51,len(meshes)
keys={k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks};assert 'blink' in keys,keys
coords=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box];lo=Vector(tuple(min(p[i] for p in coords) for i in range(3)));hi=Vector(tuple(max(p[i] for p in coords) for i in range(3)));center=(lo+hi)/2;extent=max(hi-lo)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=extent*1.18
for pos,power,size in [((2,-3,4),1000,4),((-3,-2,2),650,4),((1,3,4),900,3)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*extent);l=bpy.context.object;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler();l.data.energy=power*extent*extent;l.data.shape='DISK';l.data.size=size*extent
if scene.world is None:scene.world=bpy.data.worlds.new('ReviewWorld')
scene.world.color=(.2,.2,.2);scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False
for layer in scene.view_layers:
 if hasattr(layer.cycles,'use_denoising'):layer.cycles.use_denoising=False
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
for angle,elevation in ((0,0),(-45,0),(45,0),(-90,0),(90,0),(180,0),(0,45),(0,-45)):
 a,e=map(math.radians,(angle,elevation));cam.location=center+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*extent*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(out/f'blender_{angle}_{elevation}.png');bpy.ops.render.render(write_still=True)
(out/'blender_audit.json').write_text(json.dumps({'blender':bpy.app.version_string,'meshes':len(meshes),'shapeKeys':sorted(keys),'renderedDirections':8,'releaseApproved':False},indent=2))
