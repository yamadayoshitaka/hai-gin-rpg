"""Independent frontal render of the exported GLB, not the Blender source."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
p,out=Path(args[0]).resolve(),Path(args[1]).resolve()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p))
if '--weight-report' in args[2:]:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from verify_blender_morphs import verify
    verify(p,args[args.index('--weight-report')+1])
if '--hide-hair' in args[2:]:
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith('Hair_'):o.hide_render=True
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
eyes=[rig.matrix_world@rig.data.bones['eye.'+s].head_local for s in ('L','R')]
center=(eyes[0]+eyes[1])/2;ipd=(eyes[0]-eyes[1]).length
assert .035<ipd<.085
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=int(args[args.index('--samples')+1]) if '--samples' in args else 64;
assert 8<=scene.cycles.samples<=64;scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED';scene.render.threads=int(args[args.index('--threads')+1]) if '--threads' in args else 4
scene.world.use_nodes=True
nodes=scene.world.node_tree.nodes;links=scene.world.node_tree.links
ambient=nodes['Background'];ambient.inputs[0].default_value=(.10,.10,.10,1);ambient.inputs[1].default_value=.35
dark=nodes.new('ShaderNodeBackground');dark.inputs[0].default_value=(.009,.009,.009,1)
ray=nodes.new('ShaderNodeLightPath');mix=nodes.new('ShaderNodeMixShader')
links.new(ray.outputs['Is Camera Ray'],mix.inputs[0]);links.new(ambient.outputs[0],mix.inputs[1]);links.new(dark.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes['World Output'].inputs['Surface'])
scene.view_settings.view_transform='AgX'
# Broad, near-axis fill reduces artificial cheek occlusion without modifying anatomy,
# albedo, UVs or bone weights. Inspect both hair-on and hair-off renders.
for name,off,power,size in [('key',(-.40,-.56,.36),17,.45),('fill',(.40,-.35,.15),14,.55),('face_softbox',(0,-.72,-.025),9,.65),('rim',(.15,.18,.34),16,.26)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=center+Vector(off);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
camdata=bpy.data.cameras.new('ReferenceFront');cam=bpy.data.objects.new('ReferenceFront',camdata);scene.collection.objects.link(cam);scene.camera=cam
camdata.type='ORTHO';camdata.ortho_scale=ipd*640/138
target=center-Vector((0,0,camdata.ortho_scale*12/640))
yaw=math.radians(float(args[args.index('--yaw')+1])) if '--yaw' in args else 0.
cam.location=(target.x+2.0*math.sin(yaw),target.y-2.0*math.cos(yaw),target.z)
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(out)
bpy.ops.render.render(write_still=True)

