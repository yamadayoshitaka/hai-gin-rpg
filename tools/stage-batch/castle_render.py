import bpy,sys,json,traceback
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
def report_error(kind, value, tb):
    (out/'render-error.txt').write_text(''.join(traceback.format_exception(kind,value,tb)))
    sys.__excepthook__(kind,value,tb)
sys.excepthook=report_error
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=8
scene.cycles.use_denoising=False  # distro Blender may lack OpenImageDenoiser
for layer in scene.view_layers:
    if hasattr(layer, "cycles") and hasattr(layer.cycles, "use_denoising"):
        layer.cycles.use_denoising=False
scene.render.use_compositing=False
if getattr(scene, 'node_tree', None):
    for node in scene.node_tree.nodes:
        if node.type == "DENOISE":
            node.mute=True
scene.render.threads_mode="FIXED"
scene.render.threads=2
scene.render.resolution_x=4096
scene.render.resolution_y=4096
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG"
scene.render.image_settings.quality=90
if scene.world is None:
    scene.world=bpy.data.worlds.new('Review world')
scene.world.color=(.35,.35,.35)
try:
    scene.view_settings.view_transform='AgX'
except (TypeError, ValueError):
    scene.view_settings.view_transform='Standard'
meshes=[o for o in scene.objects if o.type=="MESH"]
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
center=(lo+hi)/2;size=(hi-lo).length
cam=bpy.data.objects.new("Review camera",bpy.data.cameras.new("Review camera"))
scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=size*1.1
sun=bpy.data.objects.new("Review sun",bpy.data.lights.new("Review sun","SUN"))
scene.collection.objects.link(sun);sun.data.energy=2;sun.rotation_euler=(.5,-.5,-.5)
views={"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0),"top":(0,0,1),"bottom":(0,0,-1),"front-left":(-1,-1,.35),"front-right":(1,-1,.35),"back-left":(-1,1,.35),"back-right":(1,1,.35)}
rows=[]
for name,d in views.items():
    cam.location=center+Vector(d).normalized()*size*2
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str((out/(name+".jpg")).resolve())
    if not Path(scene.render.filepath).is_file():
        bpy.ops.render.render(write_still=True)
    rows.append({"name":name,"render":name+".jpg","reference_status":"not_aligned"})
levels=sorted((int(o.name.split("_")[-1]),float(o.get("floor_elevation",0))) for o in scene.objects if o.type=="EMPTY" and o.name.startswith("floor_") and o.name.split("_")[-1].isdigit())
for index,level in levels:
    for o in meshes:
        parent=o.parent
        while parent and not parent.name.startswith("floor_"):parent=parent.parent
        o.hide_render=bool(parent and parent.name.split("_")[-1].isdigit() and int(parent.name.split("_")[-1])>index)
    target=Vector((center.x,center.y,level))
    cam.location=target+Vector((0,0,size*2));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str((out/f"floor-{level}.jpg").resolve())
    if not Path(scene.render.filepath).is_file():
        bpy.ops.render.render(write_still=True)
    rows.append({"name":f"floor-{level}","render":f"floor-{level}.jpg","reference_status":"not_aligned"})
(out/"render-audit.json").write_text(json.dumps(rows,indent=2))
