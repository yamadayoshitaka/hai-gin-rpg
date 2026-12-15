"""Blender background renderer. Calibration JSON supplies center, ortho_scale and optional per-view camera overrides in Blender world coordinates."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector, Matrix
src,cal,out=map(Path,sys.argv[sys.argv.index("--")+1:][:3])
cfg=json.loads(cal.read_text())
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
hair=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("hair_")]
if not hair: raise RuntimeError("No hair meshes")
scene=bpy.context.scene
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=scene.render.resolution_y=4096
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.display.shading.light="FLAT"
scene.display.shading.color_type="OBJECT"
scene.display.shading.single_color=(1,1,1)
scene.display.shading.background_type="WORLD"
scene.display.shading.show_shadows=False
scene.display.shading.show_cavity=False
scene.display.shading.show_specular_highlight=False
scene.world=bpy.data.worlds.new("MaskWorld")
scene.world.color=(0,0,0)
scene.view_settings.view_transform="Standard"
for o in scene.objects:
    if o.type=="MESH":
        o.hide_render=bool(cfg.get('hair_only',False) and o not in hair)
        o.color=(1,1,1,1) if o in hair else (0,0,0,1)
cam=bpy.data.objects.new("P586_camera",bpy.data.cameras.new("P586_camera"))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type="ORTHO"
views={"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0),"top":(0,0,1),"bottom":(0,0,-1),"front_left":(-1,-1,0),"front_right":(1,-1,0),"back_left":(-1,1,0),"back_right":(1,1,0)}
for name,direction in views.items():
    v=cfg.get("views",{}).get(name,{})
    center=Vector(v.get("center",cfg["center"]))
    scale=float(v.get("ortho_scale",cfg["ortho_scale"]))
    if scale<=0: raise ValueError("Invalid camera scale")
    d=Vector(v.get("direction",direction)).normalized()
    cam.location=center+d*max(3,scale*3)
    if "up" in v:
        up=Vector(v["up"]).normalized()
        right=up.cross(d).normalized()
        up=d.cross(right).normalized()
        cam.rotation_euler=Matrix((right,up,d)).transposed().to_euler()
    else:
        cam.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=scale
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
(out/"camera_calibration.json").write_text(json.dumps(cfg,indent=2))
