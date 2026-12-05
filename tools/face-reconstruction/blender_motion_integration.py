"""P301 motion integration prototype, invoked inside actual Blender.
No donor character meshes. Inferred anatomy is not release quality."""
import bpy, bmesh, math, json, hashlib
import numpy as np
from mathutils import Vector
from p232_anatomy import material,build_teeth,sphere
from PIL import Image
def integrate(sc,head,created,p,world,source,scale,orig,texmat,render,out,cid,a,save):
    def pos(i):return Vector(world(p[i]))
    head.hide_set(False);head.hide_render=False
    a["integration"]={"status":"RUNNING","observations":[],"motion":{}}
    report=a["integration"];save()
    # Use observed landmark loops, not Iris pixel coordinates. Remove
    # only triangles entirely inside eye or oral apertures; retain rims.
    eye_loops=[[33,160,158,133,153,144],[362,385,387,263,373,380]]
    mouth_loop=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]
    def inside(x,z,ids):
        poly=[(pos(i).x,pos(i).z) for i in ids];hit=False
        for (u,v),(s,t) in zip(poly,poly[1:]+poly[:1]):
            if (v>z)!=(t>z) and x<(s-u)*(z-v)/(t-v)+u:hit=not hit
        return hit
    bm=bmesh.new();bm.from_mesh(head.data)
    openings={}
    for name,ids in zip(["eye_R","eye_L","mouth"],eye_loops+[mouth_loop]):
        faces=[f for f in bm.faces if f.material_index==0 and inside(f.calc_center_median().x,f.calc_center_median().z,ids)]
        openings[name]=len(faces)
        if faces:bmesh.ops.delete(bm,geom=faces,context="FACES_ONLY")
    bm.to_mesh(head.data);bm.free();head.data.update()
    report["removed_aperture_faces"]=openings
    # Base face morphs use image-derived eye/mouth centers, with localized
    # smooth weights. These are test morphs, not source-validated expressions.
    mouth=(pos(13)+pos(14))/2;chin=pos(152);mw=max((pos(61)-pos(291)).length,.015)
    eye_centers=[pos(468),pos(473)]
    basis=head.shape_key_add(name="Basis")
    keys={}
    def morph(name,opening=0,spread=0,rounding=0,smile=0,brow=0,cheek=0):
        k=head.shape_key_add(name=name);keys[name]=k
        for i,v in enumerate(basis.data):
            x,y,z=v.co;dx=x-mouth.x;dz=z-mouth.z
            lip=math.exp(-((dx/(mw*.75))**2+(dz/(mw*.40))**2))
            jaw=max(0,min(1,(mouth.z-z)/max(mouth.z-chin.z,.01)))
            # restrict changes to facial front, leave back/scalp stable
            front=max(0,min(1,(.065-y)/.055))
            corner=math.exp(-((abs(dx)-mw*.43)/(mw*.19))**2-(dz/(mw*.28))**2)
            dz2=-opening*(.65*jaw+.35*lip*(1 if dz<=0 else -.15))+smile*corner
            ex=0.
            for e in eye_centers:
                ex+=math.exp(-((x-e.x)/.025)**2-((z-e.z-.016)/.014)**2)
            k.data[i].co=(x+front*(spread-rounding)*dx*lip,y-front*rounding*.014*lip,z+front*(dz2+brow*ex+cheek*corner*.3))
        return k
    specs={"A":(.020,.03,0,0,0,0),"I":(.006,.24,0,0,0,0),"U":(.007,0,.42,0,0,0),"E":(.012,.15,0,0,0,0),"O":(.016,0,.28,0,0,0)}
    for n,v in specs.items():morph(n,*v)
    for n,params in {"joy":(0,.08,0,.006,.001,.002),"anger":(0,-.03,0,-.003,-.004,0),"sad":(0,0,0,-.006,.004,0),"fun":(.014,.15,0,.010,.003,.004)}.items():
        for suffix,t in (("weak",.35),("mid",.65),("strong",1.)):
            morph(n+"_"+suffix,*(x*t for x in params))
    # Inferred dental crowns and oral cavity. Original does not show these.
    enamel=material("Inferred enamel",(.75,.70,.61),.4)
    oral=material("Inferred oral mucosa",(.15,.025,.035),.7)
    tongue_mat=material("Inferred tongue",(.38,.09,.12),.65)
    dims=[(.0075,.006,.009),(.006,.0055,.008),(.0065,.007,.009),(.0068,.0075,.007),(.007,.008,.0065),(.009,.009,.006),(.009,.009,.006)]
    ratio=max(.65,min(1.25,mw/.045));dims=[tuple(x*ratio for x in row) for row in dims]
    x,y,z=mouth
    up,ut=build_teeth("upper",(x,y+.024*ratio),.022*ratio,.018*ratio,z+.001,True,dims,enamel)
    lo,lt=build_teeth("lower",(x,y+.024*ratio),.021*ratio,.016*ratio,z-.005,False,dims,enamel)
    cav=sphere("oral_cavity_inferred",(x,y+.016,z-.004),.018*ratio,oral);cav.scale=(1,.8,.65)
    tongue=sphere("tongue_inferred",(x,y+.014,z-.009),.012*ratio,tongue_mat);tongue.scale=(1,1.3,.35)
    tongue.parent=lo
    report["teeth"]={"upper":len(ut),"lower":len(lt),"source":"inferred","integrated_collision_pass":False}
    # Animate facial morphs and coordinated jaw with distinct actions/NLA.
    def action(obj,owner,name,channel,values):
        if not owner.animation_data:owner.animation_data_create()
        act=bpy.data.actions.new(name);owner.animation_data.action=act
        for frame,value in values:
            if channel=="value":
                obj.value=value;obj.keyframe_insert(data_path="value",frame=frame)
            elif channel=="rotation_euler":
                obj.rotation_euler=value;obj.keyframe_insert(data_path=channel,frame=frame)
            else:
                obj.location=value;obj.keyframe_insert(data_path="location",frame=frame)
        owner.animation_data.action=None
        tr=owner.animation_data.nla_tracks.new();tr.name=name
        st=tr.strips.new(name,1,act);tr.mute=True
        return tr
    head_tracks={}
    for n,k in keys.items():
        head_tracks[n]=action(k,head.data.shape_keys,n,"value",[(1,0),(8,1),(16,0)])
        k.value=0
    eye_tracks={}
    for ob in created:
        if ob.name.startswith(("upper_lid","lower_lid")) and ob.data.shape_keys:
            k=ob.data.shape_keys.key_blocks[1]
            eye_tracks[ob.name]=action(k,ob.data.shape_keys,"Blink_"+ob.name,"value",[(1,0),(8,1),(16,0)])
            k.value=0
        if ob.name.startswith("sclera_"):
            action(ob,ob,"Gaze_"+ob.name,"rotation_euler",[(1,(0,0,0)),(8,(0,0,.16)),(16,(0,0,0))])
            ob.rotation_euler=(0,0,0)
    jawtracks={}
    for n,v in specs.items():
        jawtracks[n]=action(lo,lo,n+"_jaw","location",[(1,(0,0,0)),(8,(0,0,-v[0]*.75)),(16,(0,0,0))])
    lo.location=(0,0,0)
    # Independent hair is required but the portrait does not establish the
    # hidden scalp/braid. Do not manufacture a generic hairstyle as a pass.
    report["hair"]={"status":"NEEDS_REFERENCE","reason":"single view has occluded scalp and rear hairstyle","requested_views":["hair_only_front","hair_only_side","hair_only_back","bald_front"]}
    report["motion"]={"head_shape_keys":list(keys),"blink_tracks":list(eye_tracks),"jaw_tracks":list(jawtracks),"voice_sync":"NOT_CONNECTED","hair_motion":"NOT_IMPLEMENTED"}
    report["status"]="PARTIAL_INTEGRATION";save()
    # Save neutral and pose renders. Explicitly select the actual shapes.
    from PIL import ImageDraw
    sheet=Image.new("RGB",(2048,1536),(32,32,32));draw=ImageDraw.Draw(sheet)
    for i,(name,angle) in enumerate([("neutral",0),("neutral",90),("neutral",180),("neutral",270),("A",0),("I",0),("U",0),("E",0),("O",0),("joy_strong",0),("anger_strong",0),("blink",0)]):
        for n,k in keys.items():k.value=float(n==name)
        for ob in created:
            if ob.name in eye_tracks:ob.data.shape_keys.key_blocks[1].value=float(name=="blink")
        lo.location=(0,0,-specs.get(name,(0,))[0]*.75)
        bpy.context.view_layer.update()
        path=render("integrated_"+name+"_"+str(angle),angle)
        with Image.open(path) as im:sheet.paste(im,(i%4*512,i//4*512))
        draw.text((i%4*512+12,i//4*512+12),name+" "+str(angle),fill="white")
        sheet.save(out/"integrated_review.jpg",quality=94)
        report["rendered_poses"]=i+1;save()
    for k in keys.values():k.value=0
    for ob in created:
        if ob.name in eye_tracks:ob.data.shape_keys.key_blocks[1].value=0
    lo.location=(0,0,0)
    # Unmute tracks for export; export NLA as independent clips.
    for owner in [head.data.shape_keys,lo]+[o.data.shape_keys for o in created if o.type=="MESH" and o.data.shape_keys]+[o for o in created if o.name.startswith("sclera_")]:
        if owner.animation_data:
            for tr in owner.animation_data.nla_tracks:tr.mute=False
    bp=out/(cid+"_animated_INCOMPLETE.blend");bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    report["blend_sha256"]=hashlib.sha256(bp.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in sc.objects:
        if ob.type in ("MESH","EMPTY","ARMATURE"):ob.hide_set(False);ob.select_set(True)
    gp=out/(cid+"_animated_INCOMPLETE.glb")
    bpy.ops.export_scene.gltf(filepath=str(gp),export_format="GLB",use_selection=True,export_animation_mode="NLA_TRACKS")
    report["glb_sha256"]=hashlib.sha256(gp.read_bytes()).hexdigest()
    import struct
    with gp.open("rb") as f:
        magic,version,length=struct.unpack("<4sII",f.read(12));n,typ=struct.unpack("<I4s",f.read(8));doc=json.loads(f.read(n))
    report["glb_animations"]=[{"name":x.get("name"),"channels":len(x.get("channels",[]))} for x in doc.get("animations",[])]
    report["glb_meshes"]=len(doc.get("meshes",[]));save()
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(gp))
    report["glb_reimported"]=True
    report["reimport_shape_key_meshes"]=sum(bool(o.data.shape_keys) for o in bpy.context.scene.objects if o.type=="MESH")
    report["reimport_action_count"]=len(bpy.data.actions)
    report["quality_pass"]=False;save()
