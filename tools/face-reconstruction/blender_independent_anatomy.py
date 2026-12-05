"""Native Blender independent part prototypes, not integrated head anatomy.
Manual approximate Iris image landmarks; retain reference images, no donor geometry.
"""
import bpy,sys,math,json,hashlib,zipfile,io,time,os
from pathlib import Path
from mathutils import Vector
from PIL import Image
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p232_anatomy import material,build_eye,build_teeth
src,neutral,out,cid=sys.argv[sys.argv.index("--")+1:]
src,neutral,out=map(Path,(src,neutral,out));out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert cid=="iris","manual landmark profile exists only for Iris"
qa=json.loads((neutral/"audit.json").read_text())
checkpoint=neutral/f"{cid}_P300_EDITABLE_INCOMPLETE.blend"
assert qa["source_sha256"]==sha(src) and qa["checkpoint_sha256"]==sha(checkpoint)
audit={"character":cid,"status":"PARTS_INCOMPLETE","source_sha256":sha(src),"checkpoint_sha256":sha(checkpoint),"camera_calibrated":False,"integrated":False,"quality_pass":False,"releaseApproved":False,"parts":{}}
def save():(out/"audit.json").write_text(json.dumps(audit,indent=2))
save()
with zipfile.ZipFile(src) as z:
    for n in ("01_bald/front","01_bald/side90","06_detail/eyes_front","06_detail/eye_side","06_detail/mouth_open","06_detail/lips_closed","06_detail/ear_side"):
        p=out/(n.replace("/","_")+".png")
        p.write_bytes(z.read(f"candidate/{cid}/{n}.png"))
        audit.setdefault("reference_sha256",{})[n]=sha(p)
# Approximate image-space positions traced from the actual 512px frontal view.
# Depth sampled from the current evaluated Blender surface; not certified.
eye_profile={"L":{"center":[197,185],"corners":[175,219]},"R":{"center":[315,185],"corners":[293,337]}}
audit["manual_front_landmarks_px"]=eye_profile
audit["mouth_landmarks_px"]={"corners":[220,294],"center":[257,299]}
bpy.ops.wm.open_mainfile(filepath=str(checkpoint))
head=next(o for o in bpy.context.scene.objects if o.type=="MESH")
deps=bpy.context.evaluated_depsgraph_get();ev=head.evaluated_get(deps)
S=.00065
def locate(px,py):
    x=(px-256)*S;z=(420-py)*S
    ok,p,n,i=ev.ray_cast(Vector((x,-.7,z)),Vector((0,1,0)))
    if not ok:raise ValueError("front ray misses head")
    return (x,p.y,z)
eye_positions={k:locate(*v["center"]) for k,v in eye_profile.items()}
mouth=locate(257,299)
audit["head_surface_samples_m"]={"eyes":eye_positions,"mouth":mouth}
# Part-only scene: the existing neutral head is NOT modified or covered up.
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
skin=material("Iris provisional lid skin",(.57,.36,.29),.68)
white=material("Sclera",(.76,.72,.68),.32)
iris=material("Hazel iris",(.22,.15,.065),.35)
pupil=material("Pupil",(.009,.007,.004),.28)
enamel=material("Natural enamel",(.76,.70,.59),.42)
eyes=[]
for label,data in eye_profile.items():
    x,y,z=eye_positions[label]
    half=(data["corners"][1]-data["corners"][0])*S/2
    radius=max(.0148,half*1.09)
    center=(x,y+radius-.001,z)
    try:
        globe,lids,qaeye=build_eye(label,center,radius,half,.30,-.15,skin,white,iris,pupil,.0058)
        eyes.extend(lids)
        audit["parts"][label+"_eye"]={"status":"PROTOTYPE","center_m":center,"radius_m":radius,"halfwidth_m":half,**qaeye}
    except Exception as exc:
        audit["parts"][label+"_eye"]={"status":"FAIL","error":str(exc)}
    save()
# Actual dental crowns, but posterior shape and depth are inferred from an
# adult generic anatomical prior: the source shows only the anterior teeth.
mx,my,mz=mouth
dims=[(.0075,.006,.009),(.006,.0055,.008),(.0065,.007,.009),(.0068,.0075,.007),(.007,.008,.0065),(.009,.009,.006),(.009,.009,.006)]
upper,ut=build_teeth("upper",(mx,my+.027),.025,.022,mz+.001,True,dims,enamel)
lower,lt=build_teeth("lower",(mx,my+.027),.023,.020,mz-.008,False,[(w*.9,d,h*.9) for w,d,h in dims],enamel)
audit["parts"]["teeth"]={"status":"PROTOTYPE","upper":len(ut),"lower":len(lt),"posterior_dimensions":"estimated; no source-certified dental scan"}
# Independent moving eye lids. Use native shape keys with real closed/open
# values; no blank animation. The mouth has no integrated opening yet.
for ob in eyes:
    kb=ob.data.shape_keys.key_blocks[1]
    for frame,value in [(1,0),(8,1),(16,0)]:
        kb.value=value;kb.keyframe_insert(data_path="value",frame=frame)
    ob.data.shape_keys.animation_data.action.name="Blink_"+ob.name
sc.frame_set(1)
sc.world=bpy.data.worlds.new("Part review world");sc.world.use_nodes=True
sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.3,.3,.3,1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value=.55
sc.render.engine="CYCLES";sc.cycles.samples=32;sc.cycles.use_denoising=False
sc.render.resolution_x=768;sc.render.resolution_y=512;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="JPEG";sc.view_settings.view_transform="AgX"
camdata=bpy.data.cameras.new("Part camera");camdata.type="ORTHO"
cam=bpy.data.objects.new("Part camera",camdata);sc.collection.objects.link(cam);sc.camera=cam
for name,pos,power in [("Key",(-.2,-.45,.4),5),("Fill",(.3,-.3,.3),3)]:
    ld=bpy.data.lights.new(name,"AREA");ld.energy=power;ld.size=.35
    lo=bpy.data.objects.new(name,ld);sc.collection.objects.link(lo);lo.location=pos
    lo.rotation_euler=(Vector((0,0,.12))-lo.location).to_track_quat("-Z","Y").to_euler()
meshes=[o for o in sc.objects if o.type=="MESH"]
dent=set(ut+lt)
sheet=Image.new("RGB",(1536,1024))
bpy.context.preferences.filepaths.save_version=0
blend=out/"iris_independent_parts_INCOMPLETE.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend));audit["blend_sha256"]=sha(blend);save()
deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+180))
for i,(kind,angle,frame) in enumerate([("eyes",0,1),("eyes",0,8),("teeth",0,1),("teeth",35,1)]):
    if time.monotonic()+20>=deadline:break
    sc.frame_set(frame)
    for o in meshes:o.hide_render=(o in dent)!=(kind=="teeth")
    target=Vector((0,my+.01,mz)) if kind=="teeth" else Vector((0,sum(v[1] for v in eye_positions.values())/2,sum(v[2] for v in eye_positions.values())/2))
    a=math.radians(angle);cam.location=target+Vector((math.sin(a)*.4,-math.cos(a)*.4,0))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    camdata.ortho_scale=.09 if kind=="teeth" else .125
    p=out/f"{kind}_{angle}_{frame}.jpg";sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)
    with Image.open(p) as im:sheet.paste(im,(i%2*768,i//2*512))
    sheet.save(out/"iris_independent_parts_review.jpg",quality=93);audit["render_count"]=i+1;save()
for o in meshes:o.hide_render=False
sc.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes+[upper,lower]:o.select_set(True)
g=out/"iris_independent_parts_INCOMPLETE.glb"
bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",use_selection=True)
audit["glb_sha256"]=sha(g)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g))
audit["reimport_mesh_count"]=len([o for o in bpy.context.scene.objects if o.type=="MESH"])
audit["reimport_shape_key_meshes"]=sum(bool(o.data.shape_keys) for o in bpy.context.scene.objects if o.type=="MESH")
audit["glb_reimported"]=True
audit["remaining"]=["source-calibrated landmarks","eye socket and lid seam integration","ear geometry","nose and lips local topology","oral cavity, tongue and jaw rig","eyebrows/lashes","hair","all facial actions and final quality tests"]
save();print("INDEPENDENT PARTS AUDIT",json.dumps(audit),flush=True)
