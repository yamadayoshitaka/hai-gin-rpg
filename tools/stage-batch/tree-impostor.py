import bpy, math, sys, pathlib, json
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
source,out=args[:2]
out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
points=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
if not points: raise RuntimeError('Empty tree')
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)/2
size=max(hi.z-lo.z,math.hypot(hi.x-lo.x,hi.y-lo.y))*1.1
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=16
scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
world=bpy.data.worlds.new('ImpostorWorld');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.8,.8,.8,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.8
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=size;cam.data.clip_end=size*20
frames=[]
for i in range(8):
    a=i*math.tau/8
    cam.location=center+Vector((math.cos(a),math.sin(a),0))*size*3
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    name=f'view-{i:02d}.png';scene.render.filepath=str(out/name)
    bpy.ops.render.render(write_still=True)
    frames.append({'angle_degrees':i*45,'file':name})
(out/'impostor.json').write_text(json.dumps({'source':pathlib.Path(source).name,'ortho_size':size,'center':list(center),'bounds':{'min':list(lo),'max':list(hi)},'frames':frames},indent=2))
