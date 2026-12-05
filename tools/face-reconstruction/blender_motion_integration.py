"""P301 motion integration prototype, invoked inside actual Blender.
No donor character meshes. Inferred anatomy is not release quality."""
import bpy, bmesh, math, json, hashlib, time, os
import numpy as np
from mathutils import Vector
from p232_anatomy import material,build_teeth,sphere
from PIL import Image
def integrate(sc,head,created,p,world,source,scale,orig,texmat,render,out,cid,a,save,source_uv):
    def pos(i):return Vector(world(p[i]))
    head.hide_set(False);head.hide_render=False
    a["integration"]={"status":"RUNNING","observations":[],"motion":{}}
    report=a["integration"];save()
    # Use observed landmark loops, not Iris pixel coordinates. Remove
    # only triangles entirely inside eye or oral apertures; retain rims.
    eye_loops=[[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7],[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]]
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
    from blender_geometry_regression import eye_fit,run as geometric_regression
    eye_fit(head,created,report);save()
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
    near=[v.co.y for v in head.data.vertices if abs(v.co.x-x)<mw*.60 and abs(v.co.z-z)<mw*.30]
    plane=min(near) if near else y
    setback=max(y,plane)+.038*ratio
    up,ut=build_teeth("upper",(x,setback),.020*ratio,.016*ratio,z+.001,True,dims,enamel)
    lo,lt=build_teeth("lower",(x,setback),.019*ratio,.015*ratio,z-.006,False,dims,enamel)
    cav=sphere("oral_cavity_inferred",(x,setback+.009,z-.004),.019*ratio,oral);cav.scale=(1,.80,.65)
    tongue=sphere("tongue_inferred",(x,setback+.004,z-.010),.011*ratio,tongue_mat);tongue.scale=(1,1.2,.35)
    tongue.parent=lo
    bpy.context.view_layer.update()
    # Local depth regression, not a full surface collision test.
    history=[];stalls=0;method=0
    parts=ut+lt+[cav,tongue]
    trial=0;deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+120))
    while time.monotonic()+30<deadline:
        trial+=1
        bpy.context.view_layer.update()
        clearance=min((ob.matrix_world@v.co).y-plane for ob in parts for v in ob.data.vertices)
        history.append({"iteration":trial,"clearance_m":clearance,"method":method})
        if clearance>=.004:break
        shift=min(.012,max(.001,.004-clearance))
        if len(history)>1 and clearance<=history[-2]["clearance_m"]+.0001:stalls+=1
        else:stalls=0
        if stalls>=3:method+=1;stalls=0
        if method%2==0:
            up.location.y+=shift;lo.location.y+=shift;cav.location.y+=shift
        else:
            for ob in parts:
                if ob.parent is None:ob.scale.x*=.95
            up.location.y+=shift;lo.location.y+=shift;cav.location.y+=shift
    jaw_home=lo.location.copy()
    report["teeth"]={"upper":len(ut),"lower":len(lt),"source":"inferred","integrated_collision_pass":False,"lip_plane_clearance_m":clearance,"lip_plane_gate":clearance>=.004,"regression_history":history}
    # Animate facial morphs and coordinated jaw with distinct actions/NLA.
    def action(obj,owner,name,channel,values):
        if not owner.animation_data:owner.animation_data_create()
        act=bpy.data.actions.new(name+"_"+owner.name);owner.animation_data.action=act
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
            eye_tracks[ob.name]=action(k,ob.data.shape_keys,"blink","value",[(1,0),(8,1),(16,0)])
            k.value=0
        if ob.name.startswith("sclera_"):
            action(ob,ob,"gaze_right","rotation_euler",[(1,(0,0,0)),(8,(0,0,.16)),(16,(0,0,0))])
            ob.rotation_euler=(0,0,0)
    jawtracks={}
    for n,v in specs.items():
        jawtracks[n]=action(lo,lo,n,"location",[(1,tuple(jaw_home)),(8,tuple(jaw_home+Vector((0,0,-v[0]*.75)))),(16,tuple(jaw_home))])
    lo.location=jaw_home
    from blender_source_hair import build,add_anatomy
    hair,report["hair"]=build(sc,head,p,world,source,scale,texmat,out,cid,a)
    other=add_anatomy(sc,head,p,world)
    report["ears_neck"]={"objects":[o.name for o in other],"source":"inferred","seam_quality_pass":False}
    # Evaluate actual surface intersections and retain best bounded motions.
    amp=geometric_regression(head,keys,lo,jaw_home,specs,ut+lt,hair,report,save)
    for name,gain in amp.items():
        k=keys[name]
        for kv,bv in zip(k.data,basis.data):kv.co=bv.co+(kv.co-bv.co)*gain
        chosen=report["geometric_regression"]["viseme_trials"][name]["chosen"]
        offset=.003*(1-gain) if chosen and chosen["method"]%2 else 0.
        strip=jawtracks[name].strips[0]
        for fc in strip.action.fcurves:
            if fc.data_path=="location" and fc.array_index in (1,2):
                ax=fc.array_index
                for pt in fc.keyframe_points:
                    if ax==2:
                        pt.co.y=jaw_home.z+(pt.co.y-jaw_home.z)*gain
                        pt.handle_left.y=jaw_home.z+(pt.handle_left.y-jaw_home.z)*gain
                        pt.handle_right.y=jaw_home.z+(pt.handle_right.y-jaw_home.z)*gain
                    elif abs(pt.co.x-8)<.01:
                        pt.co.y+=offset;pt.handle_left.y+=offset;pt.handle_right.y+=offset
    hair_tracks={};root_errors=[]
    for ob in hair:
        if ob.data.shape_keys:
            ks=ob.data.shape_keys.key_blocks
            k=ks["HairSway"];base=ks["Basis"]
            root_errors.append(max((k.data[i].co-base.data[i].co).length for i in range(min(12,len(base.data)))))
            hair_tracks[ob.name]=action(k,ob.data.shape_keys,"HairSway","value",[(1,0),(8,1),(16,0),(24,0)])
            k.value=0
            k=ks["HairSwayOpposite"];action(k,ob.data.shape_keys,"HairSwayOpposite","value",[(1,0),(8,1),(16,0)]);k.value=0
    report["hair"]["root_max_displacement_m"]=max(root_errors,default=None)
    report["hair"]["sway_tracks"]=len(hair_tracks)
    report["motion"]={"head_shape_keys":list(keys),"blink_tracks":list(eye_tracks),"jaw_tracks":list(jawtracks),"voice_sync":"TIMING_INTERFACE_ONLY","hair_motion":"PROTOTYPE" if hair_tracks else "NOT_IMPLEMENTED"}
    (out/"voice_viseme_map.json").write_text(json.dumps({"version":1,"time_unit":"seconds","phoneme_to_clip":{"a":"A","i":"I","u":"U","e":"E","o":"O","N":"neutral","pau":"neutral","sil":"neutral"},"event_fields":["start","end","phoneme"],"external_audio_verified":False},indent=2))
    report["status"]="PARTIAL_INTEGRATION";save()
    # Save a restartable intermediate before expensive rendering.
    stageblend=out/(cid+"_integration_checkpoint.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(stageblend))
    report["checkpoint_sha256"]=hashlib.sha256(stageblend.read_bytes()).hexdigest();save()
    # Save neutral and pose renders. Explicitly select the actual shapes.
    from PIL import ImageDraw
    sheet=Image.new("RGB",(2048,2048),(32,32,32));draw=ImageDraw.Draw(sheet)
    for i,(name,angle) in enumerate([("neutral",0),("neutral",90),("neutral",180),("neutral",270),("A",0),("I",0),("U",0),("E",0),("O",0),("joy_strong",0),("anger_strong",0),("blink",0),("HairSway",0),("HairSwayOpposite",0),("sad_strong",0),("fun_strong",0)]):
        for n,k in keys.items():k.value=float(n==name)
        for ob in created:
            if ob.name in eye_tracks:ob.data.shape_keys.key_blocks[1].value=float(name=="blink")
        gain=amp.get(name,1.)
        selected=report["geometric_regression"]["viseme_trials"].get(name,{}).get("chosen")
        dy=.003*(1-gain) if selected and selected["method"]%2 else 0.
        lo.location=jaw_home+Vector((0,dy,-specs.get(name,(0,))[0]*.75*gain))
        for ob in hair:
            if ob.data.shape_keys:
                ob.data.shape_keys.key_blocks["HairSway"].value=float(name=="HairSway")
                ob.data.shape_keys.key_blocks["HairSwayOpposite"].value=float(name=="HairSwayOpposite")
        bpy.context.view_layer.update()
        path=render("integrated_"+name+"_"+str(angle),angle,Vector((0,0,-.02)),.40)
        with Image.open(path) as im:sheet.paste(im,(i%4*512,i//4*512))
        draw.text((i%4*512+12,i//4*512+12),name+" "+str(angle),fill="white")
        sheet.save(out/"integrated_review.jpg",quality=94)
        report["rendered_poses"]=i+1;save()
    for k in keys.values():k.value=0
    for ob in created:
        if ob.name in eye_tracks:ob.data.shape_keys.key_blocks[1].value=0
    lo.location=jaw_home
    for ob in hair:
        if ob.data.shape_keys:
            for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=0
    bpy.context.view_layer.update()
    spath=render("integrated_neutral_source_pose","source",Vector((0,0,.025)),.33)
    # Real render vs original, not an AI-generated beauty preview. Angle is estimated.
    cmp=Image.new("RGB",(1024,512),(42,42,42))
    # Frame the original head/hair using original landmarks, not the full costume.
    px=np.asarray(p);xmin=max(0,int(px[:468,0].min()-(px[:468,0].ptp()*.95)));xmax=min(source.width,int(px[:468,0].max()+px[:468,0].ptp()*.35));ymin=0;ymax=min(source.height,int(px[:468,1].max()+px[:468,1].ptp()*.45))
    crop=source.crop((xmin,ymin,xmax,ymax));crop.thumbnail((512,512));cmp.paste(crop,((512-crop.width)//2,(512-crop.height)//2))
    with Image.open(spath) as im:cmp.paste(im,(512,0))
    dd=ImageDraw.Draw(cmp);dd.text((12,12),"ORIGINAL",fill="white");dd.text((524,12),"BLENDER / estimated source pose",fill="white")
    cmp.save(out/"source_pose_comparison.jpg",quality=94);report["source_pose_comparison"]="source_pose_comparison.jpg";save()
    # Unmute tracks for export; export NLA as independent clips.
    for owner in [head.data.shape_keys,lo]+[o.data.shape_keys for o in created if o.type=="MESH" and o.data.shape_keys]+[o for o in created if o.name.startswith("sclera_")]+[o.data.shape_keys for o in hair if o.data.shape_keys]:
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
        magic,version,length=struct.unpack("<4sII",f.read(12));n,typ=struct.unpack("<I4s",f.read(8));doc=json.loads(f.read(n));bn,bt=struct.unpack("<I4s",f.read(8));blob=f.read(bn)
    # Inspect actual animation accessor values; name/count alone is insufficient.
    def output_values(idx):
        ac=doc["accessors"][idx];bv=doc["bufferViews"][ac["bufferView"]]
        width={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[ac["type"]]
        assert ac["componentType"]==5126
        offset=bv.get("byteOffset",0)+ac.get("byteOffset",0);stride=bv.get("byteStride",width*4)
        return np.ndarray((ac["count"],width),dtype="<f4",buffer=blob,offset=offset,strides=(stride,4)).copy()
    evidence={}
    for clip in doc.get("animations",[]):
        detail=[]
        for ch in clip["channels"]:
            sampler=clip["samplers"][ch["sampler"]];v=output_values(sampler["output"]);t=ch["target"]
            # Flattened weight accessors may hold multiple morphs per frame.
            delta=float(np.max(v)-np.min(v)) if t["path"]=="weights" else float(np.max(np.ptp(v,axis=0)))
            detail.append({"node":doc["nodes"][t["node"]].get("name"),"path":t["path"],"delta":delta,"nonconstant":delta>1e-6})
        evidence[clip.get("name")]=detail
    report["animation_channel_evidence"]=evidence
    report["viseme_joint_clip_gate"]={n:any(x["path"]=="weights" and x["nonconstant"] for x in evidence.get(n,[])) and any(x["path"]=="translation" and x["nonconstant"] for x in evidence.get(n,[])) for n in specs}
    report["hair_sway_channel_count"]=sum(x["nonconstant"] for x in evidence.get("HairSway",[]))
    report["blink_channel_count"]=sum(x["nonconstant"] for x in evidence.get("blink",[]))
    report["glb_animations"]=[{"name":x.get("name"),"channels":len(x.get("channels",[]))} for x in doc.get("animations",[])]
    report["glb_meshes"]=len(doc.get("meshes",[]));save()
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(gp))
    report["glb_reimported"]=True
    report["reimport_shape_key_meshes"]=sum(bool(o.data.shape_keys) for o in bpy.context.scene.objects if o.type=="MESH")
    report["reimport_action_count"]=len(bpy.data.actions)
    report["quality_pass"]=False;save()
