"""Visual review only. Actual Blender render, no quality percentage or release."""
import math,json
import bpy
from mathutils import Vector
from PIL import Image

def refine(skin,A):
    # Keep base mesh and morphs intact. Catmull-Clark evaluates a much
    # denser surface, not a claim of tenfold anatomical accuracy.
    mod=skin.modifiers.new("P440 dense review surface","SUBSURF")
    mod.subdivision_type="CATMULL_CLARK";mod.levels=1;mod.render_levels=2
    mod.show_only_control_edges=False
    A["p440_face_refine"]={"base_vertices":len(skin.data.vertices),"viewport_subdivision":1,"render_subdivision":2,"shape_keys_preserved":True,"accuracy_claim":False}
    bpy.context.view_layer.update()

def reference_planes(scene,views,O):
    for n,v in views.items():
        path=O/(n+"_registered.png")
        if not path.is_file():continue
        im=bpy.data.images.load(str(path.resolve()));im.pack()
        ob=bpy.data.objects.new("P440 reference "+n,None);scene.collection.objects.link(ob)
        ob.empty_display_type="IMAGE";ob.data=im
        w,h=im.size;ob.empty_display_size=max(w,h)/v["h"]
        a=math.radians(v["a"]);axis=Vector((math.cos(a),math.sin(a),0));camdir=Vector((math.sin(a),-math.cos(a),0))
        ob.location=axis*((w/2-v["cx"])/v["h"])-camdir*.85+Vector((0,0,1-(h/2-v["top"])/v["h"]))
        ob.rotation_euler=camdir.to_track_quat("Z","Y").to_euler()
        ob.hide_render=True;ob.hide_set(True)

def render(scene,O,montage,kind,parts=None):
    scene.frame_set(1);bpy.context.view_layer.update()
    cam=scene.camera;assert cam
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_cavity=False
    sh.light="STUDIO";sh.show_specular_highlight=True;sh.color_type="TEXTURE"
    scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard"
    old={ob:ob.hide_render for ob in scene.objects if ob.type=="MESH"}
    if parts is not None:
        wanted=set(parts)
        for ob in old:ob.hide_render=ob not in wanted
    dirs=[("front",0,0),("left",90,0),("back",180,0),("right",270,0),("left45",45,0),("right45",315,0),("top",0,90),("under",0,-90)]
    pics=[]
    try:
        for name,a,e in dirs:
            a,e=math.radians(a),math.radians(e)
            c=Vector((0,0,.55));cam.location=c+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*3
            cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
            cam.data.type="ORTHO";cam.data.ortho_scale=1.35
            path=O/("p440_"+kind+"_"+name+".jpg")
            scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
            pics.append((Image.open(path).copy(),name))
        montage(pics,"p440_"+kind+"_review.jpg",cols=4,cell=640)
    finally:
        for ob,hide in old.items():ob.hide_render=hide
