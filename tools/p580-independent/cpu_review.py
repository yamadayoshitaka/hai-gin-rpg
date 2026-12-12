import bpy
import cv2
import numpy as np
from mathutils import Vector
from calibration import DIRECTIONS
from pathlib import Path

def render_reviews(head,cells,out,used):
    out=Path(out)
    folder=out/"views"
    folder.mkdir(exist_ok=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x=768
    scene.render.resolution_y=768
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.world=bpy.data.worlds.new("Review world")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.35,.35,.35,1)
    mat=bpy.data.materials.new("Clay")
    mat.diffuse_color=(.65,.48,.37,1)
    head.data.materials.clear()
    head.data.materials.append(mat)
    for p in head.data.polygons: p.use_smooth=True
    points=[head.matrix_world@Vector(v) for v in head.bound_box]
    center=sum(points,Vector((0,0,0)))/8
    extent=max(max(p[i] for p in points)-min(p[i] for p in points) for i in range(3))
    cam=bpy.data.objects.new("Review camera",bpy.data.cameras.new("Review camera"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type="ORTHO"
    cam.data.ortho_scale=extent*1.25
    cam.data.clip_start=.001
    light=bpy.data.objects.new("Review key",bpy.data.lights.new("Review key","AREA"))
    scene.collection.objects.link(light)
    light.data.energy=12
    light.data.shape="DISK"
    light.data.size=extent*2
    refs={c["direction"]:c for c in cells if c["group"]=="bald" and c.get("geometry_reference")}
    for name,d in DIRECTIONS.items():
        direction=Vector(d).normalized()
        cam.location=center+direction*extent*4
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        light.location=cam.location+Vector((extent*.7,0,extent))
        light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()
        target=folder/(name+".jpg")
        scene.render.filepath=str(target.resolve())
        bpy.ops.render.render(write_still=True)
        panels=[]
        for label,path in [("SOURCE",refs.get(name,{}).get("processed_file")),("MODEL",target),("DIFFERENCE",out/"regression"/(name+"_difference.jpg"))]:
            im=cv2.imread(str(path)) if path and Path(path).exists() else None
            panel=np.full((800,768,3),40,np.uint8)
            if im is not None:
                h,w=im.shape[:2]; s=min(768/w,768/h)
                im=cv2.resize(im,(round(w*s),round(h*s)))
                y=32+(768-im.shape[0])//2;x=(768-im.shape[1])//2
                panel[y:y+im.shape[0],x:x+im.shape[1]]=im
            cv2.putText(panel,label if im is not None else label+" unavailable",(12,23),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),1,cv2.LINE_AA)
            panels.append(panel)
        cv2.imwrite(str(folder/(name+"_comparison.jpg")),np.hstack(panels))
