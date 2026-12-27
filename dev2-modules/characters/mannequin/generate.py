"""DEV2 mannequin prototype. Blender 3.6+ background: blender -b -P generate.py -- --out /tmp/mannequins
Unapproved anatomy/rig engineering candidate; not a photoreal character."""
import bpy, math, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body_parameters import profile, DEFAULTS
from rig_joint_limits import apply_joint_constraints
from rig_anatomy_audit import audit_rig
from mathutils import Vector

def args():
    a=sys.argv
    i=a.index("--")+1 if "--" in a else len(a)
    return a[i:]
argv=args()
out=argv[argv.index("--out")+1] if "--out" in argv else "/tmp/dev2-mannequins"
os.makedirs(out,exist_ok=True)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def bone(arm,name,head,tail,parent=None):
    b=arm.edit_bones.new(name);b.head=head;b.tail=tail
    if parent:b.parent=arm.edit_bones[parent]
def material(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*rgb,1)
    p.inputs["Roughness"].default_value=.78
    return m
def ellipsoid(name,loc,scale,mat,bone_name,rig,segments=24,rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=loc)
    o=bpy.context.object;o.name=name
    o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    group=o.vertex_groups.new(name=bone_name)
    group.add(list(range(len(o.data.vertices))),1,"REPLACE")
    mod=o.modifiers.new("AnatomicalArmature","ARMATURE");mod.object=rig
    o.parent=rig
    return o
def build(sex,lod,height_cm=None,mass_kg=None,build_type="standard"):
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    female=sex=="female"
    body=profile(sex, height_cm=height_cm, mass_kg=mass_kg, build_type=build_type)
    f=body["height_scale"]
    shoulder=(.34 if female else .40)*body["shoulder_scale"]
    hip=(.36 if female else .33)*body["hip_scale"]
    data=bpy.data.armatures.new("HumanoidSkeleton")
    rig=bpy.data.objects.new("Rig_"+sex,data);bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    spec=[
    ("root",(0,0,.93*f),(0,0,1.04*f),None),
    ("pelvis",(0,0,1.00*f),(0,0,1.12*f),"root"),
    ("spine",(0,0,1.12*f),(0,0,1.35*f),"pelvis"),
    ("chest",(0,0,1.35*f),(0,0,1.55*f),"spine"),
    ("neck",(0,0,1.55*f),(0,0,1.66*f),"chest"),
    ("head",(0,0,1.66*f),(0,0,1.83*f),"neck")]
    for side,sign in (("L",1),("R",-1)):
        x=sign
        spec.extend([
        ("clavicle."+side,(x*.09,0,1.52*f),(x*shoulder*.62,0,1.51*f),"chest"),
        ("upper_arm."+side,(x*shoulder*.62,0,1.51*f),(x*(shoulder*.62+.23),0,1.25*f),"clavicle."+side),
        ("forearm."+side,(x*(shoulder*.62+.23),0,1.25*f),(x*(shoulder*.62+.41),0,1.03*f),"upper_arm."+side),
        ("hand."+side,(x*(shoulder*.62+.41),0,1.03*f),(x*(shoulder*.62+.49),0,.96*f),"forearm."+side),
        ("thigh."+side,(x*hip*.35,0,1.01*f),(x*hip*.36,0,.57*f),"pelvis"),
        ("shin."+side,(x*hip*.36,0,.57*f),(x*hip*.36,0,.13*f),"thigh."+side),
        ("foot."+side,(x*hip*.36,0,.13*f),(x*hip*.36,-.13,.08*f),"shin."+side),
        ("toe."+side,(x*hip*.36,-.13,.08*f),(x*hip*.36,-.23,.08*f),"foot."+side)])
        for j in range(5):
            nm="finger%d.%s"%(j+1,side)
            hx=x*(shoulder*.62+.49+j*.008)
            spec.append((nm,(hx,0,.96*f),(hx+x*.025,0,.91*f),"hand."+side))
    for name,h,t,p in spec:bone(data,name,h,t,p)
    bpy.ops.object.mode_set(mode="OBJECT");rig.select_set(False)
    constrained=apply_joint_constraints(rig)
    rig_audit=audit_rig(rig,sex)
    skin=material("neutral_skin_"+sex,(.56,.39,.30) if female else (.50,.34,.27))
    eyes=material("neutral_eyes",(.8,.78,.74))
    seg=16 if lod==0 else (12 if lod==1 else 8)
    ring=12 if lod==0 else (8 if lod==1 else 6)
    def part(n,loc,scale,b,mat=skin):
        return ellipsoid(n,tuple(v*f if i==2 else v for i,v in enumerate(loc)),tuple(v*body["soft_tissue_scale"] if i<2 else v*f for i,v in enumerate(scale)),mat,b,rig,seg,ring)
    part("pelvis", (0,0,1.04),(hip*.66,.18,.16),"pelvis")
    part("abdomen",(0,0,1.24),(.19,.15,.22),"spine")
    part("thorax",(0,0,1.44),(shoulder*.79,.17,.20),"chest")
    part("neck",(0,0,1.60),(.075,.075,.11),"neck")
    head=part("head",(0,0,1.75),(.113,.105,.145),"head")
    # Neutral head geometry is intentionally placeholder; final identity deferred.
    for side,sgn in (("L",1),("R",-1)):
        x=sgn
        part("upper_arm."+side,(x*(shoulder*.62+.10),0,1.39),(.095,.092,.18),"upper_arm."+side)
        part("forearm."+side,(x*(shoulder*.62+.32),0,1.14),(.066,.065,.17),"forearm."+side)
        part("hand."+side,(x*(shoulder*.62+.45),0,.99),(.057,.035,.083),"hand."+side)
        part("thigh."+side,(x*hip*.35,0,.80),(.112,.116,.24),"thigh."+side)
        part("shin."+side,(x*hip*.36,0,.36),(.078,.08,.23),"shin."+side)
        part("foot."+side,(x*hip*.36,-.08,.09),(.092,.16,.06),"foot."+side)
        for j in range(5):
            part("finger%d.%s"%(j+1,side),(x*(shoulder*.62+.49+j*.008),0,.94),(.013,.014,.045),"finger%d.%s"%(j+1,side))
    # Morph target on head, exported to GLB; neutral shape preserved.
    basis=head.shape_key_add(name="Basis")
    key=head.shape_key_add(name="headWidth")
    for v in key.data:v.co.x*=1.10
    key.value=0
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for o in bpy.context.scene.objects:
        if o.type=="MESH":o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    path=os.path.join(out,sex+"_lod"+str(lod)+".glb")
    bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",use_selection=True,export_skins=True,export_morph=True,export_apply=False)
    assert os.path.getsize(path)>1024,path
    # Human-review preview from the exact LOD0 scene exported to GLB.
    # This is an engineering prototype, not a photoreal quality approval.
    if sex=="female" and lod==0:
        from mathutils import Vector
        scene=bpy.context.scene
        scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version[0]<5 else "BLENDER_EEVEE"
        scene.render.resolution_x=720;scene.render.resolution_y=960
        scene.render.resolution_percentage=100
        scene.render.film_transparent=True
        scene.render.image_settings.file_format="PNG"
        scene.render.image_settings.color_mode="RGBA"
        for label,location in (("front",(0,-4.2,1.15)),("side",(4.2,0,1.15)),("back",(0,4.2,1.15))):
            camera_data=bpy.data.cameras.new("preview_camera_"+label)
            camera=bpy.data.objects.new("preview_camera_"+label,camera_data)
            scene.collection.objects.link(camera)
            camera.location=location
            direction=Vector((0,0,0.95))-camera.location
            camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
            camera_data.type="ORTHO";camera_data.ortho_scale=2.25
            scene.camera=camera
            light_data=bpy.data.lights.new("preview_light_"+label,"AREA")
            light=bpy.data.objects.new("preview_light_"+label,light_data)
            scene.collection.objects.link(light)
            light.location=(location[0]*0.65-1.2,location[1]*0.65-1.0,3.0)
            light_data.energy=900;light_data.shape="DISK";light_data.size=4
            light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat("-Z","Y").to_euler()
            scene.render.filepath=os.path.join(out,"female_lod0_preview_"+label+".png")
            bpy.ops.render.render(write_still=True)
            assert os.path.getsize(scene.render.filepath)>1024
            bpy.data.objects.remove(light,do_unlink=True)
            bpy.data.objects.remove(camera,do_unlink=True)
    return {"file":os.path.basename(path),"bytes":os.path.getsize(path),"bones":len(data.bones),"mesh_parts":len([o for o in bpy.context.scene.objects if o.type=="MESH"]),"constrained_bones":constrained,"rig_audit":rig_audit,"approved":False,"placementAllowed":False}
manifest=[]
height_cm=float(argv[argv.index("--height-cm")+1]) if "--height-cm" in argv else None
mass_kg=float(argv[argv.index("--mass-kg")+1]) if "--mass-kg" in argv else None
build_type=argv[argv.index("--build-type")+1] if "--build-type" in argv else "standard"
for sex in ("female","male"):
    for lod in (0,1,2):manifest.append(build(sex,lod,height_cm,mass_kg,build_type))
with open(os.path.join(out,"manifest.json"),"w") as f:json.dump({"status":"prototype_unapproved","parameters":{"height_cm":height_cm,"mass_kg":mass_kg,"build_type":build_type},"assets":manifest},f,indent=2)
print("MANNEQUIN_GENERATED",len(manifest))
