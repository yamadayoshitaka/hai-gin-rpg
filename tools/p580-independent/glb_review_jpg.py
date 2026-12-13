import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
from PIL import Image, ImageOps, ImageDraw
args=sys.argv[sys.argv.index("--")+1:]
model,source=map(Path,args[:2])
hair=len(args)>2 and args[2]=="hair"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(model))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert meshes
for mat in bpy.data.materials:
    if not mat.use_nodes: continue
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    p=next((n for n in nodes if n.type=="BSDF_PRINCIPLED"),None)
    out=next((n for n in nodes if n.type=="OUTPUT_MATERIAL"),None)
    if p is None or out is None: continue
    e=nodes.new("ShaderNodeEmission")
    socket=p.inputs["Base Color"]
    if socket.is_linked: links.new(socket.links[0].from_socket,e.inputs[0])
    else: e.inputs[0].default_value=socket.default_value
    links.new(e.outputs[0],out.inputs["Surface"])
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2; span=(hi-lo).length
scene=bpy.context.scene
scene.render.engine="CYCLES"; scene.cycles.samples=1
scene.render.resolution_x=640; scene.render.resolution_y=640; scene.render.resolution_percentage=100
scene.view_settings.view_transform="Standard"
scene.world=bpy.data.worlds.new("Review background"); scene.world.color=(.12,.12,.12)
scene.render.image_settings.file_format="JPEG"
cam=bpy.data.objects.new("Review camera",bpy.data.cameras.new("Review camera")); scene.collection.objects.link(cam); scene.camera=cam
cam.data.type="ORTHO"; cam.data.ortho_scale=span*1.08
views=[("front",(0,-1,0),"front"),("back",(0,1,0),"back"),("left",(1,0,0),"left_profile"),("right",(-1,0,0),"right_profile"),("front_left",(1,-1,0),"left_45"),("front_right",(-1,-1,0),"right_45"),("back_left",(1,1,0),"left_rear_45"),("back_right",(-1,1,0),"right_rear_45"),("top",(0,0,1),"top"),("bottom",(0,0,-1),"bottom")]
sheet=Image.new("RGB",(2560,3400),"white"); draw=ImageDraw.Draw(sheet)
cameras=json.loads((model.parent/"review_cameras.json").read_text())
for i,(name,d,slot) in enumerate(views):
    direction=Vector(d).normalized(); cam.location=center+direction*span*3
    up=Vector((0,1,0)) if abs(direction.z)>.99 else Vector((0,0,1))
    right=up.cross(direction).normalized(); up=direction.cross(right).normalized()
    from mathutils import Matrix
    cam.rotation_euler=Matrix((right,up,direction)).transposed().to_euler()
    cam.data.shift_x=0; cam.data.shift_y=0
    cam.data.ortho_scale=span*1.08
    if name in cameras:
        v=cameras[name]; p=v["projection"]; h,w=v["shape"]
        scale=math.sqrt(sum(a*a for a in p[0][:3]))
        side=max(h,w); cam.data.ortho_scale=side/scale
        u=sum(p[0][j]*center[j] for j in range(3))+p[0][3]
        vv=sum(p[1][j]*center[j] for j in range(3))+p[1][3]
        cam.data.shift_x=(w/2-u)/side
        cam.data.shift_y=(vv-h/2)/side
    target=model.parent/("render_"+name+".jpg"); scene.render.filepath=str(target); bpy.ops.render.render(write_still=True)
    x=(i%2)*1280; y=(i//2)*680
    draw.text((x+10,y+8),name+" / ORIGINAL",fill="black"); draw.text((x+650,y+8),"GLB / UNLIT",fill="black")
    if hair:
        hs={"left":"left","right":"right","front_left":"left_45","front_right":"right_45","back_left":"left_rear_45","back_right":"right_rear_45"}.get(name,name)
        matches=list(source.glob("**/assy/"+hs+".*")) or list(source.glob("**/hair/"+hs+".*"))
    else: matches=list(source.glob("**/bald/"+slot+".*"))
    if matches:
        with Image.open(matches[0]) as im: sheet.paste(ImageOps.pad(im.convert("RGB"),(640,640),color=(100,100,100)),(x,y+30))
    else: draw.text((x+20,y+300),"Original unavailable",fill="black")
    with Image.open(target) as im: sheet.paste(im.convert("RGB"),(x+640,y+30))
sheet.save(model.parent/("hair_comparison.jpg" if hair else "glb_comparison.jpg"),quality=92)
