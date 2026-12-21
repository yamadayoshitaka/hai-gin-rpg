"""Blender CLI: render candidate GLB from six orthographic directions."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
REPO=Path(__file__).resolve().parents[3]
def run(model,out,resolution=512):
    out=Path(out).resolve()
    if (REPO/"work/registration").resolve() not in out.parents:
        raise ValueError("candidate output required")
    if not 64<=resolution<=2048: raise ValueError("invalid resolution")
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(Path(model).resolve()))
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    if not points: raise ValueError("empty model")
    low=Vector([min(p[i] for p in points) for i in range(3)])
    high=Vector([max(p[i] for p in points) for i in range(3)])
    center=(low+high)/2
    extent=(high-low).length
    if not math.isfinite(extent) or extent<=0: raise ValueError("invalid bounds")
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.resolution_x=scene.render.resolution_y=resolution
    scene.render.resolution_percentage=100
    scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.show_shadows=False
    scene.display.shading.show_cavity=False
    cam_data=bpy.data.cameras.new("ReviewCamera")
    cam=bpy.data.objects.new("ReviewCamera",cam_data)
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam_data.type="ORTHO"
    cam_data.ortho_scale=extent*1.1
    cam_data.clip_end=max(100,extent*10)
    views={"front":(0,-1,0),"right":(1,0,0),"back":(0,1,0),"left":(-1,0,0),"top":(0,0,1),"bottom":(0,0,-1)}
    records={}
    for name,direction in views.items():
        cam.location=center+Vector(direction)*extent*3
        if name in ("top","bottom"):
            cam.rotation_euler=(0,0,0) if name=="top" else (math.pi,0,0)
        else:
            cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)
        records[name]={"path":name+".png","direction":direction,"cameraPosition":list(cam.location),"cameraRotation":list(cam.rotation_euler)}
    (out/"views.json").write_text(json.dumps({"status":"candidate","projection":"orthographic","resolutionPx":resolution,"orthoScaleM":cam_data.ortho_scale,"centerM":list(center),"boundsM":[list(low),list(high)],"views":records},indent=2))
if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    run(args[0],args[1],int(args[2]) if len(args)>2 else 512)
