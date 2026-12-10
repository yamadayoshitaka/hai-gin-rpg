"""Render actual PBR material and exported normals from the review GLB in Cycles CPU."""
import bpy,math,json,os
from pathlib import Path
from mathutils import Vector
from PIL import Image,ImageDraw
O=Path("work/p527")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
# Check the static original, not only the decimated animation copy.
bpy.ops.import_scene.gltf(filepath=str(O/"P527_full_face_motion.glb"))
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8
scene.cycles.use_denoising=False
scene.render.resolution_x=320;scene.render.resolution_y=320;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.film_transparent=False
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get("Background");bg.inputs[0].default_value=(.24,.24,.24,1);bg.inputs[1].default_value=.5
meshes=[q for q in scene.objects if q.type=="MESH"];assert meshes
points=[q.matrix_world@Vector(c) for q in meshes for c in q.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)*.5;size=max(hi-lo)
camdata=bpy.data.cameras.new("P527_camera");cam=bpy.data.objects.new("P527_camera",camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type="ORTHO";camdata.ortho_scale=size*1.18
def light(name,position,power,diameter):
    data=bpy.data.lights.new(name,"AREA");data.energy=power;data.shape="DISK";data.size=diameter
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=center+Vector(position)*size;ob.rotation_euler=(center-ob.location).to_track_quat("-Z","Y").to_euler();return ob
key=light("key",(-1.4,-2,1.6),180*size*size,1.2*size)
fill=light("fill",(1.5,-1,.4),65*size*size,1.7*size)
rim=light("rim",(0,2,1.3),120*size*size,1.1*size)
out=Image.new("RGB",(4*320,4*350),(25,30,38));dr=ImageDraw.Draw(out);renders=[]
for i,(name,d) in enumerate([("front",(0,-1,0)),("right",(1,0,0)),("rear",(0,1,0)),("left",(-1,0,0)),("rear oblique",(1,1,.15)),("forehead",(0,-1,.35)),("underside",(0,-1,-.65)),("crown",(0,0,1))]):
    dv=Vector(d).normalized();cam.location=center+dv*size*3;cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    # Camera-relative grazing key highlights cut ridges on every side.
    side=dv.cross(Vector((0,0,1)))
    if side.length<.01:side=Vector((1,0,0))
    side.normalize()
    key.location=center+(dv*1.8+side*.9+Vector((0,0,1))*1.5)*size
    key.rotation_euler=(center-key.location).to_track_quat("-Z","Y").to_euler()
    path=O/("pbr_%02d.png"%i);scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    im=Image.open(path).convert("RGB");x=i%4*320;y=i//4*350*2
    out.paste(im,(x,y+30));dr.text((x+5,y+7),name+" | PBR",fill="white")
    # Diagnostic-only emission material copy uses the identical color
    # input as the actual PBR shader. Never export this as the final GLB.
    changes=[]
    for material in bpy.data.materials:
        if not material.use_nodes:continue
        nt=material.node_tree;bs=next((n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"),None)
        output=next((n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output),None)
        if bs is None or output is None:continue
        inp=output.inputs["Surface"]
        if not inp.is_linked:continue
        prior=inp.links[0].from_socket
        emit=nt.nodes.new("ShaderNodeEmission");color=bs.inputs["Base Color"]
        if color.is_linked:nt.links.new(color.links[0].from_socket,emit.inputs["Color"])
        else:emit.inputs["Color"].default_value=color.default_value
        nt.links.new(emit.outputs[0],inp);changes.append((nt,emit,prior,inp))
    try:
        path=O/("unlit_%02d.png"%i);scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
        out.paste(Image.open(path).convert("RGB"),(x,y+380));dr.text((x+5,y+357),name+" | unlit reference",fill="white")
    finally:
        for nt,emit,prior,inp in changes:nt.nodes.remove(emit);nt.links.new(prior,inp)
    renders.append(name)
out.save(O/"P527_pbr_lighting_review.jpg",quality=94)
(O/"P527_pbr_audit.json").write_text(json.dumps({"engine":"Cycles CPU","samples":8,"views":renders,"actual_final_motion_glb":True,"paired_unlit":True,"visual_approved":False},indent=2))
print("P527_PBR_COMPLETE",flush=True)

# Actual exported facial morphs rendered in the same front camera.
# Source coordinate target errors are in expression_audit; render approval
# remains separate. No claim of a closed eye merely because a morph exists.
camdata.ortho_scale=size*.62
fc=center+Vector((0,0,size*.06))
cam.location=fc+Vector((0,-3*size,0));cam.rotation_euler=(fc-cam.location).to_track_quat("-Z","Y").to_euler()
key.location=fc+Vector((-1,-2,1.4))*size;key.rotation_euler=(fc-key.location).to_track_quat("-Z","Y").to_euler()
frames=["neutral","A","I","U","E","O","M","blink","joy","anger","sad","surprise"]
panel=Image.new("RGB",(4*320,3*350),(25,30,38));d2=ImageDraw.Draw(panel)
for i,name in enumerate(frames):
    for o in meshes:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.value=float(k.name==name)
    bpy.context.view_layer.update()
    path=O/("face_%02d.png"%i);scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    x=i%4*320;y=i//4*350;panel.paste(Image.open(path).convert("RGB"),(x,y+30));d2.text((x+5,y+7),name+" | final GLB",fill="white")
panel.save(O/"P527_face_frame_review.jpg",quality=94)

panel=Image.new("RGB",(5*320,2*350),(25,30,38));d2=ImageDraw.Draw(panel)
for i,name in enumerate("AIUEO"):
    for o in meshes:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.value=float(k.name==name)
    bpy.context.view_layer.update()
    for unlit in (False,True):
        changes=[]
        if unlit:
            for material in bpy.data.materials:
                if not material.use_nodes:continue
                nt=material.node_tree;bs=next((n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"),None);out=next((n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output),None)
                if bs is None or out is None or not out.inputs["Surface"].is_linked:continue
                inp=out.inputs["Surface"];prior=inp.links[0].from_socket
                emit=nt.nodes.new("ShaderNodeEmission");color=bs.inputs["Base Color"]
                if color.is_linked:nt.links.new(color.links[0].from_socket,emit.inputs["Color"])
                else:emit.inputs["Color"].default_value=color.default_value
                nt.links.new(emit.outputs[0],inp);changes.append((nt,emit,prior,inp))
        try:
            path=O/("vowel_"+name+("_unlit" if unlit else "_pbr")+".png");scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
            x=i*320;y=int(unlit)*350;panel.paste(Image.open(path).convert("RGB"),(x,y+30));d2.text((x+5,y+7),name+(" | unlit" if unlit else " | PBR"),fill="white")
        finally:
            for nt,emit,prior,inp in changes:nt.nodes.remove(emit);nt.links.new(prior,inp)
panel.save(O/"P527_vowel_lighting_review.jpg",quality=94)
