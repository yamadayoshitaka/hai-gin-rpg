"""Render four orthographic alpha masks with explicit reference framing."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
def main():
    src,framing,out=map(Path,sys.argv[sys.argv.index("--")+1:])
    config=json.loads(framing.read_text());out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.resolution_percentage=100
    scene.display.shading.show_shadows=False
    scene.display.shading.show_cavity=False
    cam=bpy.data.objects.new("ReviewCamera",bpy.data.cameras.new("ReviewCamera"));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO"
    for view,direction in {"front":(0,-1,0),"right":(1,0,0),"back":(0,1,0),"left":(-1,0,0)}.items():
        f=config[view];center=Vector(f["center"]);scale=float(f["ortho_scale"]);w,h=f["resolution"]
        if not math.isfinite(scale) or scale<=0 or not all(math.isfinite(x) for x in center) or min(w,h)<32 or w*h>16000000: raise ValueError("invalid framing")
        cam.location=center+Vector(direction)*max(10,scale*4);cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale=scale;cam.data.clip_end=max(1000,scale*20)
        scene.render.resolution_x=w;scene.render.resolution_y=h
        path=out/(view+"_rgba.png");scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        img=bpy.data.images.load(str(path),check_existing=False)
        import numpy as np
        pixels=np.empty(w*h*4,dtype=np.float32);img.pixels.foreach_get(pixels)
        mask=(pixels.reshape(h,w,4)[:,:,3]>=.5).astype(np.float32)
        result=bpy.data.images.new(view+"_mask",width=w,height=h,alpha=False)
        rgba=np.ones((h,w,4),dtype=np.float32);rgba[:,:,:3]=mask[:,:,None];result.pixels.foreach_set(rgba.ravel());result.filepath_raw=str(out/(view+"_mask.png"));result.file_format="PNG";result.save()
        bpy.data.images.remove(img);bpy.data.images.remove(result)
if __name__=="__main__":main()
