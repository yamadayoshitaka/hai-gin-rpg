"""Cycles visual review of imported GLB, not an approval or map placement."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
glb=out/"meadow-geometry-test.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
models=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert models,"No imported meshes"
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=24
scene.render.resolution_x=900;scene.render.resolution_y=650;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
world=bpy.data.worlds.new("daylight");world.use_nodes=True;world.node_tree.nodes["Background"].inputs["Strength"].default_value=.7;scene.world=world
sun=bpy.data.lights.new("Sun","SUN");sun.energy=2.1
obj=bpy.data.objects.new("Sun",sun);scene.collection.objects.link(obj);obj.rotation_euler=(.5,-.5,-.4)
camera_data=bpy.data.cameras.new("review camera");cam=bpy.data.objects.new("review camera",camera_data);scene.collection.objects.link(cam);scene.camera=cam
for label,pos,target in [("oblique",(5,-7,4.3),(0,0,.08)),("low",(3,-5,.72),(0,0,.12)),("top",(0,-.01,7),(0,0,0))]:
 cam.location=pos;direction=Vector(target)-cam.location;cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler();camera_data.type="ORTHO";camera_data.ortho_scale=5.8 if label!="low" else 4.5
 scene.render.filepath=str(out/("cycles-"+label+".png"));bpy.ops.render.render(write_still=True)
(out/"cycles-review.json").write_text(json.dumps({"views":["oblique","low","top"],"samples":24,"visualApproved":False,"note":"Human visual inspection required; no auto approval."},indent=2))
