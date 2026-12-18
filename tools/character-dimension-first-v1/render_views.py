"""blender -b model.blend -P render_views.py -- input.json output_dir
render: {resolution,ortho_scale_mm,center_mm:[x,y,z]}
Produces transparent orthographic PNGs and alpha masks for regression.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

def main(source,out):
    data=json.loads(Path(source).read_text(encoding="utf-8"))
    scene=bpy.context.scene
    if scene.get("character_id")!=data["characterId"]:
        raise ValueError("Character mismatch")
    spec=data["render"]
    res=spec["resolution"]
    scale=spec["ortho_scale_mm"]/1000
    center=Vector([v/1000 for v in spec["center_mm"]])
    if type(res)!=int or not 64<=res<=4096 or not math.isfinite(scale) or scale<=0 or not all(math.isfinite(v) for v in center):
        raise ValueError("Invalid camera calibration")
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=16
    scene.render.resolution_x=res
    scene.render.resolution_y=res
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.view_settings.view_transform="Standard"
    world=bpy.data.worlds.new("InspectionWorld")
    world.use_nodes=True
    world.node_tree.nodes.get("Background").inputs[0].default_value=(0.8,0.8,0.8,1)
    world.node_tree.nodes.get("Background").inputs[1].default_value=0.8
    scene.world=world
    cam=bpy.data.objects.new("InspectionCamera",bpy.data.cameras.new("InspectionCamera"))
    scene.collection.objects.link(cam)
    cam.data.type="ORTHO"
    cam.data.ortho_scale=scale
    cam.data.clip_end=max(100,scale*10)
    scene.camera=cam
    for name,direction in {"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0)}.items():
        cam.location=center+Vector(direction)*max(3,scale*2)
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)
    (out/"calibration.json").write_text(json.dumps({"mm_per_pixel":scale*1000/res,"resolution":res,"center_mm":spec["center_mm"],"ortho_scale_mm":spec["ortho_scale_mm"]},indent=2),encoding="utf-8")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
