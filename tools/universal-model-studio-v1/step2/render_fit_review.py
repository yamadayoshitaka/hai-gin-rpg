"""Review an existing head GLB without editing it (CPU Cycles)."""
import bpy, sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
model=Path(args[0]).resolve();out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model))
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8;scene.cycles.use_denoising=False
scene.render.resolution_x=440;scene.render.resolution_y=600;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.world.color=(.22,.22,.22)
camd=bpy.data.cameras.new("review");camd.type="ORTHO";camd.ortho_scale=.77
cam=bpy.data.objects.new("camera",camd);scene.collection.objects.link(cam);scene.camera=cam
for name,pos,power,size in [("key",(.4,.6,.65),18,.75),("fill",(-.6,.4,.23),12,.75),("rim",(0,-.45,.5),24,.6)]:
    ld=bpy.data.lights.new(name,"AREA");ld.energy=power;ld.size=size
    ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector((0,0,.03))-ob.location).to_track_quat("-Z","Y").to_euler()
for name,axis in [("front",(0,1,0)),("right",(1,0,0)),("back",(0,-1,0)),("left",(-1,0,0))]:
    target=Vector((0,0,-.13));cam.location=target+Vector(axis)*1.3
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
