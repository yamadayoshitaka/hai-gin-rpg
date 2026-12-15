"""Generate a conservative candidate; acceptance requires independent rerender and comparison."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image
from scipy.ndimage import distance_transform_edt
src,cal,refs,renders,out=map(Path,sys.argv[sys.argv.index("--")+1:][:5])
cfg=json.loads(cal.read_text())
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
scene=bpy.context.scene
cam=bpy.data.objects.new("FitCamera",bpy.data.cameras.new("FitCamera"))
scene.collection.objects.link(cam)
cam.data.type="ORTHO"
scene.render.resolution_x=scene.render.resolution_y=4096
scene.render.resolution_percentage=100
views={"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0),"top":(0,0,1),"bottom":(0,0,-1),"front_left":(-1,-1,0),"front_right":(1,-1,0),"back_left":(-1,1,0),"back_right":(1,1,0)}
parts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("hair_") and "accessory" not in o.name]
if not parts: raise RuntimeError("Missing hair")
delta={o.name:np.zeros((len(o.data.vertices),3)) for o in parts}
votes={o.name:np.zeros(len(o.data.vertices)) for o in parts}
for view,direction in views.items():
    v=cfg.get("views",{}).get(view,{})
    center=Vector(v.get("center",cfg["center"]))
    scale=float(v.get("ortho_scale",cfg["ortho_scale"]))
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
    bpy.context.view_layer.update()
    ref=np.asarray(Image.open(refs/(view+".png")).convert("L"))>127
    actual=np.asarray(Image.open(renders/(view+".png")).convert("L"))>127
    if ref.shape!=(4096,4096) or actual.shape!=ref.shape or not ref.any(): raise ValueError(view)
    dist,idx=distance_transform_edt(~ref,return_indices=True)
    from scipy.ndimage import binary_erosion
    missing=ref&~actual
    boundary=actual&~binary_erosion(actual,iterations=3)
    md,mi=distance_transform_edt(~missing,return_indices=True) if missing.any() else (None,None)
    right=cam.matrix_world.to_3x3()@Vector((1,0,0))
    up=cam.matrix_world.to_3x3()@Vector((0,1,0))
    for o in parts:
        for i,vert in enumerate(o.data.vertices):
            p=world_to_camera_view(scene,cam,o.matrix_world@vert.co)
            x,y=int(p.x*4096),int((1-p.y)*4096)
            if not (0<=x<4096 and 0<=y<4096 and p.z>0): continue
            if actual[y,x] and not ref[y,x] and dist[y,x]<=256:
                dy,dx=idx[:,y,x]-[y,x]
            elif md is not None and boundary[y,x] and ref[y,x] and 0<md[y,x]<=96:
                dy,dx=mi[:,y,x]-[y,x]
            else:
                continue
            move=(right*float(dx)-up*float(dy))*(scale/4096)
            delta[o.name][i]+=np.array(move)
            votes[o.name][i]+=1
audit={}
for o in parts:
    if o.data.shape_keys: raise RuntimeError("Hair shape keys require separate preservation handling")
    inv=o.matrix_world.to_3x3().inverted()
    moved=0
    for i,v in enumerate(o.data.vertices):
        if votes[o.name][i]<2: continue
        shift=Vector(delta[o.name][i]/votes[o.name][i])*.25
        if shift.length>.001: shift.normalize(); shift*=.001
        v.co+=inv@shift
        moved+=1
    audit[o.name]={"moved_vertices":moved,"vertex_count":len(o.data.vertices)}
bpy.data.objects.remove(cam,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"P586_candidate.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"P586_candidate.glb"),export_format="GLB")
(out/"deform_audit.json").write_text(json.dumps({"parts":audit,"candidate_only":True,"max_step_m":.001},indent=2))
