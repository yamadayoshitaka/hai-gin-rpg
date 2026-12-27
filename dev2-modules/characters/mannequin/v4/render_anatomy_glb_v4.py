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
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=False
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
scene.render.resolution_x=720;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
target=mid+Vector((0,1.06*ipd,-.82*ipd));d.ortho_scale=ipd*7.0
views={"front":(0,-2,0),"left":(2,0,0),"right":(-2,0,0),"rear":(0,2,0),"crown":(0,0,2)}
def draw(label,vec,aim,scale):
    d.ortho_scale=scale;cam.location=aim+Vector(vec);cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True)

# Close face inspection, including actual neutral and no-hair anatomy.
target=mid+Vector((0,.45*ipd,-.43*ipd))
if len(args)<4 or args[3]!="sample-only":
    draw("V4_R3_front",(0,-2,0),target,ipd*3.85)
    draw("V4_R3_three_quarter",(1.1,-1.8,0),target,ipd*3.85)
for ob in bpy.data.objects:
    if ob.type=="MESH" and ob.name.startswith("Hair_"):ob.hide_render=True
if len(args)<4 or args[3]!="sample-only":
    draw("V4_R3_front_no_hair",(0,-2,0),target,ipd*3.85)
    draw("V4_R3_side_no_hair",(2,0,0),target,ipd*3.85)
if len(args)>2:
    import json
    sys.path.insert(0,str(Path(__file__).parent))
    from apply_anatomy_parameters_v4 import apply
    schema=json.loads(Path(args[2]).read_text())
    sample={}
    for side in ("L","R"):
        sample.update({"eye_"+side+"_tear_bag_volume":.8,"eye_"+side+"_tear_trough_depth":.65,
             "eye_"+side+"_upper_lid_open":.45,"contour_"+side+"_jawline_width":-1.45,
             "contour_"+side+"_malar_volume":1.2,"nose_"+side+"_ala_width":-.85,
             "ear_"+side+"_protrusion":-.9,"mouth_"+side+"_lower_vermilion":.65})
    sample.update({"nose_dorsum_projection":.8,"chin_height":-.9,"nose_tip_projection":-.7})
    apply(schema,sample)
    draw("V4_R3_anatomy_parameter_test",(0,-2,0),target,ipd*3.85)
    (out/"parameter_test_mm.json").write_text(json.dumps(sample,indent=2))
