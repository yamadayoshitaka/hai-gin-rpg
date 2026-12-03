"""Blender verification for independent reference rebuilds; does not overwrite GLB."""
import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0]).resolve()
out=Path(args[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
scene=bpy.context.scene
meshes=[o for o in scene.objects if o.type=='MESH']
assert meshes,'No meshes'
keys={k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks}
for group in [('joy','happy'),('anger','angry'),('sadness','sad'),('fun','laugh'),('blink',),('viseme_A',),('viseme_I',),('viseme_U',),('viseme_E',),('viseme_O',),('viseme_M',)]:
    assert any(k.lower() in {x.lower() for x in keys} for k in group),group
coords=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
lo=Vector(tuple(min(p[i] for p in coords) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in coords) for i in range(3)))
center=(lo+hi)/2
extent=max(hi-lo)
assert extent>0
# glTF imports Y-up into Blender Z-up, frontal glTF +Z maps to Blender -Y.
bpy.ops.object.camera_add()
camera=bpy.context.object
scene.camera=camera
camera.data.type='ORTHO'
camera.data.ortho_scale=extent*1.18
camera.data.clip_end=max(100.,extent*20)
for pos,power,size in [((2,-3,4),1000,4),((-3,-2,2),650,4),((1,3,4),900,3)]:
    bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*extent)
    light=bpy.context.object
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=power*extent*extent
    light.data.shape='DISK'
    light.data.size=size*extent
if scene.world is None: scene.world=bpy.data.worlds.new('ReviewWorld')
scene.world.color=(.2,.2,.2)
scene.render.engine='CYCLES'
scene.cycles.samples=24
# Ubuntu Blender build lacks OpenImageDenoiser.
scene.cycles.use_denoising=False
for layer in scene.view_layers:
    if hasattr(layer.cycles,'use_denoising'): layer.cycles.use_denoising=False
scene.render.resolution_x=640
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
for angle,elevation in ((0,0),(-45,0),(45,0),(-90,0),(90,0),(180,0),(0,45),(0,-45)):
    a,e=math.radians(angle),math.radians(elevation)
    camera.location=center+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*extent*3
    camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/('blender_%s_%s.png'%(angle,elevation)))
    bpy.ops.render.render(write_still=True)
audit={'blender':bpy.app.version_string,'meshes':len(meshes),'shapeKeys':sorted(keys),'actions':[a.name for a in bpy.data.actions],'renderedDirections':8,'releaseApproved':False,'note':'Static material renders and import check; dynamic penetration and reference approval separate.'}
(out/'blender_audit.json').write_text(json.dumps(audit,indent=2))
