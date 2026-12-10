"""Render real full-body GLB; camera uses actual head/lip coordinates.
Compare original mouth PNG crops with the final evaluated GLB, not a
synthetic drawing. Source crops are illustrative, not registered IoU."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
from PIL import Image,ImageDraw
import numpy as np
O=Path("work/p528")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(O/"P528_bald_full_body.glb"))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
body=[o for o in meshes if "body_neutral_base" in o.name.lower()]
assert len(body)==1
head=[o for o in meshes if o not in body]
lips=[o for o in head if o.name.lower() in ("upper_lip","lower_lip") or o.name.lower().startswith(("upper_lip.","lower_lip."))]
assert len(lips)>=2
def bounds(obs):
    p=np.array([tuple(o.matrix_world@Vector(c)) for o in obs for c in o.bound_box])
    return Vector(p.min(0)),Vector(p.max(0))
lo,hi=bounds(meshes);center=(lo+hi)*.5;size=float(hi.z-lo.z)
hl,hh=bounds(head);hc=(hl+hh)*.5;H=float(hh.z-hl.z)
ll,lh=bounds(lips);mc=(ll+lh)*.5
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.film_transparent=False
scene.world.use_nodes=True;scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.35,.35,.35,1);scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.65
camdata=bpy.data.cameras.new("ReviewCamera");cam=bpy.data.objects.new("ReviewCamera",camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type="ORTHO"
def light(n,power):
    d=bpy.data.lights.new(n,"AREA");d.energy=power;d.shape="DISK";o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);return o
key=light("key",180);fill=light("fill",65);rim=light("rim",100)
def camera(target,view,scale,lighting_scale):
    d=Vector(view).normalized();cam.location=target+d*max(scale*3,1);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();camdata.ortho_scale=scale
    side=d.cross(Vector((0,0,1)))
    if side.length<.01:side=Vector((1,0,0))
    side.normalize()
    for o,offset,power,width in [(key,d*2+side*.8+Vector((0,0,1.3)),180,1.2),(fill,d*1.5-side*1.4+Vector((0,0,.4)),65,1.7),(rim,-d*1.7+Vector((0,0,1)),100,1.1)]:
        o.location=target+offset*lighting_scale;o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler();o.data.energy=power*lighting_scale**2;o.data.size=width*lighting_scale
def pose(name):
    for o in head:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.value=float(k.name==name)
    bpy.context.view_layer.update()
def render(name,unlit=False):
    changes=[]
    if unlit:
        for m in bpy.data.materials:
            if not m.use_nodes:continue
            nt=m.node_tree;bs=next((n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"),None);out=next((n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output),None)
            if bs is None or out is None or not out.inputs["Surface"].is_linked:continue
            inp=out.inputs["Surface"];prior=inp.links[0].from_socket;em=nt.nodes.new("ShaderNodeEmission");color=bs.inputs["Base Color"]
            if color.is_linked:nt.links.new(color.links[0].from_socket,em.inputs["Color"])
            else:em.inputs["Color"].default_value=color.default_value
            nt.links.new(em.outputs[0],inp);changes.append((nt,em,prior,inp))
    try:
        p=O/(name+".png");scene.render.filepath=str(p.resolve());bpy.ops.render.render(write_still=True);return Image.open(p).convert("RGB")
    finally:
        for nt,em,prior,inp in changes:nt.nodes.remove(em);nt.links.new(prior,inp)
pose("neutral")
panel=Image.new("RGB",(4*480,510),(29,34,40));d=ImageDraw.Draw(panel)
for i,(n,v) in enumerate([("front",(0,-1,0)),("left",(1,0,0)),("back",(0,1,0)),("right",(-1,0,0))]):
    camera(center,v,size*1.10,size)
    panel.paste(render("body_"+n),(i*480,30));d.text((i*480+8,7),n+" | actual GLB",fill="white")
panel.save(O/"P528_full_body_review.jpg",quality=94)
audit=json.loads((O/"P528_body_audit.json").read_text())
neck=Vector((hc.x,hc.y,float(audit["neck_cut_world"])))
panel=Image.new("RGB",(4*480,2*510),(29,34,40));d=ImageDraw.Draw(panel)
for i,(n,v) in enumerate([("front",(0,-1,0)),("left",(1,0,0)),("back",(0,1,0)),("right",(-1,0,0)),("left45",(1,-1,0)),("right45",(-1,-1,0)),("back_left",(1,1,0)),("back_right",(-1,1,0))]):
    camera(neck,v,.28,.28);x=i%4*480;y=i//4*510
    panel.paste(render("neck_"+n),(x,y+30));d.text((x+8,y+7),n+" | neck join",fill="white")
panel.save(O/"P528_neck_join_review.jpg",quality=94)
camera(hc,(0,-1,0),H*1.18,H)
panel=Image.new("RGB",(4*480,2*510),(29,34,40));d=ImageDraw.Draw(panel)
for i,(n,v) in enumerate([("front",(0,-1,0)),("left",(1,0,0)),("back",(0,1,0)),("right",(-1,0,0)),("left45",(1,-1,0)),("right45",(-1,-1,0)),("top",(0,0,1)),("bottom",(0,0,-1))]):
    camera(hc,v,H*1.18,H);x=i%4*480;y=i//4*510;panel.paste(render("head_"+n),(x,y+30));d.text((x+8,y+7),n,fill="white")
panel.save(O/"P528_bald_head_review.jpg",quality=94)
manifest=json.loads((O/"face_input/native/candidate_manifest.json").read_text());source=json.loads((O/"P528_source_opening_audit.json").read_text())
panel=Image.new("RGB",(5*480,3*510),(29,34,40));d=ImageDraw.Draw(panel)
# Crop based on actual mouth height, not full-head bounding box.
camera(mc,(0,-1,0),H*.40,H)
for i,name in enumerate("AIUEO"):
    r=manifest["slots"]["assy/viseme_"+name];im=Image.open(O/"face_input/native"/r["path"]).convert("RGB")
    a=np.array(source[name]["native_mouth_coordinates"],float);mid=(a[0]+a[1])*.5;w=max(5,float(np.ptp(a[:,0])));half=w*1.25
    crop=im.crop((int(mid[0]-half),int(mid[1]-half),int(mid[0]+half),int(mid[1]+half))).resize((480,480),Image.Resampling.LANCZOS)
    x=i*480;panel.paste(crop,(x,30));d.text((x+8,7),name+" | source crop (not registered)",fill="white")
    pose(name)
    for j,unlit in enumerate((False,True),1):
        y=j*510;panel.paste(render("mouth_"+name+("_unlit" if unlit else "_pbr"),unlit),(x,y+30));d.text((x+8,y+7),name+(" | unlit" if unlit else " | PBR"),fill="white")
panel.save(O/"P528_mouth_source_lighting_review.jpg",quality=94)
(O/"P528_review_audit.json").write_text(json.dumps({"camera_center":"actual neutral lip bounds","body_views":4,"head_views":8,"vowels":5,"actual_glb":True,"source_crops_registered":False,"visual_approved":False},indent=2))
