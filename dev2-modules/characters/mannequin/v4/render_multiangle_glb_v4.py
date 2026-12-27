"""Render actual exported GLB, not source Blender geometry. No visual approval."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
glb,out=Path(args[0]).resolve(),Path(args[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(glb))
rig=next(o for o in bpy.data.objects if o.type=="ARMATURE")
eyes=[rig.matrix_world@rig.data.bones["eye."+s].head_local for s in ("L","R")]
mid=(eyes[0]+eyes[1])*.5;ipd=(eyes[0]-eyes[1]).length
assert .035<ipd<.085
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=48;scene.cycles.use_denoising=False
scene.render.threads_mode="FIXED";scene.render.threads=6
scene.world.use_nodes=True
nodes=scene.world.node_tree.nodes;links=scene.world.node_tree.links
bg=nodes["Background"];bg.inputs[0].default_value=(.13,.13,.13,1);bg.inputs[1].default_value=.42
dark=nodes.new("ShaderNodeBackground");dark.inputs[0].default_value=(.026,.026,.026,1)
ray=nodes.new("ShaderNodeLightPath");mix=nodes.new("ShaderNodeMixShader")
links.new(ray.outputs["Is Camera Ray"],mix.inputs[0]);links.new(bg.outputs[0],mix.inputs[1]);links.new(dark.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes["World Output"].inputs["Surface"])
scene.view_settings.view_transform="AgX"
for name,off,power,size in [('key',(-.40,-.56,.36),15,.45),('fill',(.40,-.35,.15),11,.55),('front_softbox',(0,-.72,-.025),6,.65),('rear_fill',(-.35,.56,.2),10,.52),('rim',(.15,.18,.34),12,.30)]:
    d=bpy.data.lights.new(name,"AREA");d.energy=power;d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=mid+Vector(off);o.rotation_euler=(mid-o.location).to_track_quat("-Z","Y").to_euler()
d=bpy.data.cameras.new("Multiangle");cam=bpy.data.objects.new("Multiangle",d);scene.collection.objects.link(cam);scene.camera=cam;d.type="ORTHO"
scene.render.resolution_x=640;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
target=mid+Vector((0,1.06*ipd,-.82*ipd));d.ortho_scale=ipd*7.0
views={"front":(0,-2,0),"left":(2,0,0),"right":(-2,0,0),"rear":(0,2,0),"crown":(0,0,2)}
def draw(label,vec,aim,scale):
    d.ortho_scale=scale;cam.location=aim+Vector(vec);cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True)
for label,vec in views.items():
    draw(label,vec,target if label!="crown" else mid+Vector((0,ipd*1.06,0)),ipd*(5.3 if label=="crown" else 7.0))
for ob in bpy.data.objects:
    if ob.type=="MESH" and ob.name.startswith("Hair_"):ob.hide_render=True
draw("front_no_hair",views["front"],target,ipd*7)
