"""Blender batch. Candidate only; never writes registry or maps."""
import argparse, dataclasses, hashlib, json, math, os, sys, struct
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from quad_cage_v3 import Params, build, audit, subdivide, G

def mat(name,color,rough=.72):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=rough
    if name=="Skin":
        ss=bs.inputs.get("Subsurface Weight") or bs.inputs.get("Subsurface")
        if ss is not None:ss.default_value=.04
    return m

def meshobj(name,v,f,m):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    if mesh.validate(verbose=False):raise RuntimeError("mesh had invalid geometry: "+name)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    mesh.materials.append(m)
    for q in mesh.polygons:q.use_smooth=True
    return obj

def rig_for(c):
    arm=bpy.data.armatures.new("DEV2_Humanoid");rig=bpy.data.objects.new("DEV2_Humanoid",arm)
    bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig
    rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for n,h,t,par in c.bones:
        b=arm.edit_bones.new(n);b.head=h;b.tail=t
        if par:b.parent=arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    # Existing DEV2 stable names are retained (including finger1..5).
    limits={}
    for pb in rig.pose.bones:
        n=pb.name.split('.')[0]
        if n in ("forearm","shin"):
            m=pb.constraints.new("LIMIT_ROTATION");m.owner_space="LOCAL"
            m.use_limit_x=True;m.min_x=math.radians(-145 if n=="forearm" else -5);m.max_x=math.radians(5 if n=="forearm" else 145)
            limits[pb.name]=[math.degrees(m.min_x),math.degrees(m.max_x)]
        pb.rotation_mode="XYZ"
    rig["runtime_joint_limit_contract"]=json.dumps(limits)
    return rig

def bind(o,rig,c,region=None):
    # Normalized inverse distance to anatomically adjacent segments; max four.
    groups={b.name:o.vertex_groups.new(name=b.name) for b in rig.data.bones}
    seg={n:(Vector(h),Vector(t)) for n,h,t,_ in c.bones}
    side_lists={s:[n for n in seg if n.endswith("."+s)] for s in ("L","R")}
    head_z=seg["head"][0].z; hip_z=seg["pelvis"][0].z
    for v in o.data.vertices:
        x,y,z=v.co;s="L" if x>=0 else "R"
        if region=="head": names=["head"]
        elif z>=head_z:
            # Jaw weighting restricted to lower facial third / front.
            names=["head","neck"]+ (["jaw"] if y<-.018 and z<head_z+.048 else [])
        elif z>hip_z:
            names=["pelvis","spine","chest","neck","head"]+[n for n in side_lists[s] if not n.startswith(("thigh","shin","foot","toe"))]
        else:
            names=["pelvis"]+[n for n in side_lists[s] if n.startswith(("thigh","shin","foot","toe"))]
            # Hands extend to pelvis level in A pose.
            if abs(x)>.24: names=[n for n in side_lists[s] if n.startswith(("upper_arm","forearm","hand","finger"))]
        def dist(n):
            a,b=seg[n];d=b-a;t=max(0,min(1,(v.co-a).dot(d)/d.length_squared))
            return (v.co-(a+t*d)).length
        adjacent=sorted(names,key=dist)[:4]
        # Sharper influence near a bone; no detached groups.
        vals=[1/(dist(n)**2+.00018)**2 for n in adjacent];tot=sum(vals)
        for n,w in zip(adjacent,vals):groups[n].add([v.index],w/tot,"REPLACE")
    mod=o.modifiers.new("CommonSkeleton","ARMATURE");mod.object=rig;mod.use_deform_preserve_volume=True
    o.parent=rig
    err=max(abs(sum(g.weight for g in v.groups)-1) for v in o.data.vertices)
    return {"weight_max_error":err,"max_influences":max(len(v.groups) for v in o.data.vertices)}

def uv_map(o,c):
    # Deterministic per-loop front/back atlas: not a hand-painted anatomical unwrap.
    # 4 panels body front/back and head front/back. Seams are split in GLB.
    ztop=max(v.co.z for v in o.data.vertices);hz=c.bones[5][1][2]
    width=max(abs(v.co.x) for v in o.data.vertices)*2
    uv=o.data.uv_layers.new(name="ReferenceProjectionUV")
    for face in o.data.polygons:
        front=face.normal.y<0;head=sum(o.data.vertices[i].co.z for i in face.vertices)/len(face.vertices)>=hz
        for li in face.loop_indices:
            x,y,z=o.data.vertices[o.data.loops[li].vertex_index].co
            if head:
                u=.5+x/(.25*ztop/1.7);vv=(z-hz)/max(ztop-hz,.001)
            else:u=.5+x/width;vv=z/max(hz,.001)
            u=max(.002,min(.998,u));vv=max(.002,min(.998,vv))
            uv.data[li].uv=((u+(0 if front else 1))*.5,(vv+(1 if head else 0))*.5)

def add_texture(m,path):
    # Explicit user-authorized atlas only; embedded PBR base color in exported GLB.
    im=bpy.data.images.load(str(Path(path).resolve()),check_existing=True)
    node=m.node_tree.nodes.new("ShaderNodeTexImage");node.image=im
    m.node_tree.links.new(node.outputs["Color"],m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])

def morphs(o,p,c,level):
    o.shape_key_add(name="Basis")
    targets=[]
    for name in ("build","shoulder","hip","waist","chest","muscle","head_width","jaw","cheek","nose","nose_width","eye_spacing","eye_size","brow","mouth_width","lips","chin","ear_size","neck","hand","foot"):
        cur=getattr(p,name)
        step=.10 if cur<=1.08 else -.10
        if name in ("build","muscle"):step=.10 if cur<=.55 else -.10
        variant=build(dataclasses.replace(p,**{name:cur+step}))
        assert variant.f==c.f
        v,f=(subdivide(variant.v,variant.f) if level else (variant.v,variant.f))
        key=o.shape_key_add(name=f"shape_{name}")
        for j,co in enumerate(v):key.data[j].co=co
        key.slider_min=-1;key.slider_max=1;targets.append(key.name)
    bones={b[0]:b for b in c.bones}
    # Local bulge targets for joint flexion. Runtime drivers are not in glTF.
    for side in ("L","R"):
        for joint,bone,r in [("shoulder","upper_arm",.063),("elbow","forearm",.055),("hip","thigh",.085),("knee","shin",.065),("ankle","foot",.041)]:
            a=Vector(bones[bone+"."+side][1]);b=Vector(bones[bone+"."+side][2]);axis=(b-a).normalized()
            key=o.shape_key_add(name="corrective_"+joint+"."+side)
            for j,v in enumerate(o.data.vertices):
                d=v.co-a;along=d.dot(axis);rad=d-axis*along
                w=math.exp(-.5*(along/r)**2)*math.exp(-.5*((rad.length-r*.66)/(r*.6))**2)
                key.data[j].co=v.co+rad.normalized()*(.010*w if rad.length>1e-5 else 0)
            targets.append(key.name)
    return targets

def tube(name,coords,radii,m,rig,c,profile=8):
    v=[];f=[]
    for k,center in enumerate(coords):
        tangent=(Vector(coords[min(k+1,len(coords)-1)])-Vector(coords[max(0,k-1)])).normalized()
        a=tangent.cross(Vector((0,1,0)))
        if a.length<.01:a=tangent.cross(Vector((1,0,0)))
        a.normalize();b=tangent.cross(a).normalized()
        for j in range(profile):
            t=2*math.pi*j/profile;v.append(tuple(Vector(center)+a*(math.cos(t)*radii[k])+b*(math.sin(t)*radii[k]*.40)))
    for k in range(len(coords)-1):
        for j in range(profile):a=k*profile+j;b=k*profile+(j+1)%profile;f.append((a,b,b+profile,a+profile))
    f.extend([tuple(range(profile-1,-1,-1)),tuple(range(len(v)-profile,len(v)))])
    obj=meshobj(name,v,f,m);bind(obj,rig,c,"head");return obj

def hair_for(p,rig,c,lod,config=None):
    """Scalp-following modular locks; section settings are independent."""
    config=config or {};s=p.height/1.7;objects=[]
    sections={
      "bang_center":(-math.pi/2-.33,-math.pi/2+.33,1.23,0.00,9),
      "bang_left":(-math.pi/2+.30,-.28,1.52,.020,9),
      "bang_right":(-math.pi+.28,-math.pi/2-.30,1.43,.013,9),
      "temple_left":(-.30,.04,1.92,.030,6),
      "temple_right":(math.pi-.04,math.pi+.30,1.92,.030,6),
      "side_left":(.04,.69,2.0,.067,10),
      "side_right":(math.pi-.69,math.pi-.04,2.0,.067,10),
      "back_upper":(.63,math.pi-.63,1.82,.037,16),
      "back_middle":(.63,math.pi-.63,2.02,.050,16),
      "back_lower":(.47,math.pi-.47,2.11,.075,16)}
    unknown=set(config)-set(sections)-{"color"}
    if unknown:raise ValueError("Unknown hair sections "+str(unknown))
    color=config.get("color",[.063,.038,.025])
    if len(color)!=3 or not all(0<=x<=1 for x in color):raise ValueError("hair color")
    m=mat("Hair",tuple(color),.45)
    hcenter=1.50+(1.605-1.50)*p.head_height
    rz=.110*p.head_height
    def scalp(theta,phi,extra=0):
        R=p.hair_volume
        return Vector(((.106*p.head_width*R+extra)*math.sin(phi)*math.cos(theta)*s,
                    (.011+(.102*R+extra)*math.sin(phi)*math.sin(theta))*s,
                    (hcenter+(rz+extra)*math.cos(phi))*s))
    def cap_end(theta):
        # Forehead kept visible; side/back coverage follows hairline.
        a=math.sin(theta)
        return 1.34+.60*max(0,a)+.24*(1-abs(a))
    capv=[];capf=[];N=48 if lod==0 else 24;K=12 if lod==0 else 8
    for k in range(K):
        for j in range(N):
            theta=2*math.pi*j/N;phi=.004+(cap_end(theta)-.004)*k/(K-1)
            capv.append(tuple(scalp(theta,phi)))
    for k in range(K-1):
        for j in range(N):a=k*N+j;b=k*N+(j+1)%N;capf.append((a,b,b+N,a+N))
    capf.append(tuple(range(N-1,-1,-1)))
    obj=meshobj("hair_scalp",capv,capf,m);bind(obj,rig,c,"head");objects.append(obj)
    for name,(lo,hi,end,hang,count) in sections.items():
        opt=config.get(name,{})
        if set(opt)-{"length","volume","wave","sweep","offset_x","offset_y"}:raise ValueError(name)
        length=opt.get("length",1.);volume=opt.get("volume",1.);wave=opt.get("wave",p.hair_wave);sweep=opt.get("sweep",.25);offset_x=opt.get("offset_x",0.);offset_y=opt.get("offset_y",0.)
        if not .4<=length<=1.8 or not .4<=volume<=1.8 or not 0<=wave<=1 or not -.8<=sweep<=.8 or not -.03<=offset_x<=.03 or not -.03<=offset_y<=.03:raise ValueError(name+" controls out of range")
        if lod:count=max(3,count//(2 if lod==1 else 5))
        for i in range(count):
            frac=(i+.5)/count;theta=lo+(hi-lo)*frac
            phase=math.sin((i+1)*2.399)
            endphi=end+.06*phase
            root=.12+.12*(.5+.5*phase)
            pts=[];rs=[];steps=13 if lod==0 else 8
            for j in range(steps):
                t=j/(steps-1);phi=root+(endphi-root)*min(1,t/.75)
                theta2=theta+sweep*(1-t)+.055*wave*math.sin(t*math.pi*2+phase)
                point=scalp(theta2,phi,.006+.004*volume)
                if t>.75:
                    q=(t-.75)/.25
                    point.z-=hang*q*p.hair_length*length*s
                    point.x+=(.004*math.cos(theta)*q+offset_x)*s;point.y+=(.003*math.sin(theta)*q+offset_y)*s
                pts.append(tuple(point))
                rs.append((.002+.011*volume*math.sin(math.pi*(.08+.91*t))**.60)*s)
            objects.append(tube("hair_"+name+"_"+str(i),pts,rs,m,rig,c,8 if lod==0 else 6))
    return objects

def attach_face(p,rig,c):
    # Simple visible eyes/brows; placeholder secondary features, not photoreal.
    s=p.height/1.7;eyes=mat("EyeWhite",(.67,.64,.59),.4);iris=mat("Iris",(.09,.15,.12),.35);pupil=mat("Pupil",(.008,.009,.008),.35);brow=mat("Brow",(.10,.062,.035),.65)
    result=[]
    for side in (-1,1):
        cx=side*.035*p.eye_spacing*s;cz=1.595*s;ey=-.073*s
        for name,rx,rz,dy,m in [("eye",.020*p.eye_size,.008*p.eye_size,0,eyes),("iris",.0065,.0065,-.002,iris),("pupil",.0031,.0031,-.0035,pupil)]:
            v=[(cx,ey+dy*s,cz)];f=[]
            for j in range(24):
                ang=2*math.pi*j/24;v.append((cx+rx*s*math.cos(ang),ey+(dy+.003)*s,cz+rz*s*math.sin(ang)))
            for j in range(24):f.append((0,j+1,(j+1)%24+1))
            obj=meshobj(name+str(side),v,f,m);bind(obj,rig,c,"head");result.append(obj)
        pts=[(cx+(.020*(j/8-.5)*2)*s,(-.076-.005*math.sin(j/8*math.pi))*s,(1.615+.004*math.sin(j/8*math.pi)*p.brow)*s) for j in range(9)]
        result.append(tube("brow"+str(side),pts,[.0015*s]*9,brow,rig,c,6))
    return result

def glb_info(path):
    with open(path,"rb") as f:
        magic,ver,size=struct.unpack("<4sII",f.read(12));length,typ=struct.unpack("<II",f.read(8));d=json.loads(f.read(length))
    assert magic==b"glTF" and ver==2 and size==path.stat().st_size and typ==0x4E4F534A
    primitives=[p for mesh in d.get("meshes",[]) for p in mesh["primitives"]]
    tris=sum(d["accessors"][p["indices"]]["count"]//3 for p in primitives if "indices" in p)
    return {"bytes":size,"triangles":tris,"skins":len(d.get("skins",[])),"joints":max((len(s["joints"]) for s in d.get("skins",[])),default=0),
            "morph_targets":max((len(p.get("targets",[])) for p in primitives),default=0),
            "skinned_primitives":sum("JOINTS_0" in p["attributes"] and "WEIGHTS_0" in p["attributes"] for p in primitives),
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}

def render(out,height,threads,head=False):
    scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=32
    scene.cycles.use_denoising=False;scene.render.threads_mode="FIXED";scene.render.threads=threads
    scene.render.resolution_x=480;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.world.color=(.28,.28,.28)
    for name,loc,energy,size in [("key",(-3,-4,5),420,4),("fill",(3,-2,3),230,3),("rim",(1,3,4),350,3)]:
        d=bpy.data.lights.new(name,"AREA");d.energy=energy;d.shape="DISK";d.size=size
        ob=bpy.data.objects.new(name,d);scene.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((0,0,height/2))-ob.location).to_track_quat("-Z","Y").to_euler()
    d=bpy.data.cameras.new("Orthographic");cam=bpy.data.objects.new("Orthographic",d);scene.collection.objects.link(cam);scene.camera=cam;d.type="ORTHO";d.ortho_scale=height*1.15
    for label,pos in [("front",(0,-4)),("side",(4,0)),("back",(0,4))]:
        target=Vector((0,0,height*.51));cam.location=(pos[0],pos[1],target.z)
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True)
    if head:
        d.ortho_scale=.38*height/1.7;target=Vector((0,0,height*.935));cam.location=(.13,-4,target.z);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/"head.png");bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",required=True);ap.add_argument("--params");ap.add_argument("--hair",action="store_true");ap.add_argument("--hair-config");ap.add_argument("--texture");ap.add_argument("--render",action="store_true");ap.add_argument("--threads",type=int,default=4);ap.add_argument("--lod",type=int,choices=[0,1,2],default=None)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    p=Params(**json.loads(Path(a.params).read_text()) if a.params else {}).validate()
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);c=build(p)
    report={"generator":"stitched_quad_v3","parameters":dataclasses.asdict(p),"cage":audit(c),"lods":[],
        "approved":False,"placementAllowed":False,"publicationAllowed":False,"human_reviewed":False,
        "limitations":["eye rims are stitched; eyeballs and mouth/ear detail are prototypes, not final anatomical topology","feet have no individual toe loops","UV front/back projection is provisional","pose morphs not automatically driven by glTF","no image-based automatic landmark detector or device performance proof"]}
    for lod in ([a.lod] if a.lod is not None else [1,2,0]):
        bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
        rig=rig_for(c);m=mat("Skin",(.42,.45,.47),.68)
        if a.texture:add_texture(m,a.texture)
        v,f=subdivide(c.v,c.f) if lod==0 else (c.v,c.f)
        body=meshobj("ContinuousBody",v,f,m)
        uv_map(body,c);weights=bind(body,rig,c)
        targets=morphs(body,p,c,1 if lod==0 else 0) if lod!=2 else []
        if lod==2:
            bpy.context.view_layer.objects.active=body;body.select_set(True)
            dec=body.modifiers.new("DistantLOD","DECIMATE");dec.ratio=.48
            bpy.ops.object.modifier_move_up(modifier=dec.name);bpy.ops.object.modifier_apply(modifier=dec.name)
            # Decimation can merge influences, so re-normalize after applying.
            for vx in body.data.vertices:
                g=sorted([(x.group,x.weight) for x in vx.groups],key=lambda x:-x[1]);keep=g[:4];total=sum(w for _,w in keep)
                for i,_ in g:body.vertex_groups[i].remove([vx.index])
                for i,w in keep:body.vertex_groups[i].add([vx.index],w/total,"REPLACE")
            weights={"weight_max_error":max(abs(sum(g.weight for g in vx.groups)-1) for vx in body.data.vertices),"max_influences":max(len(vx.groups) for vx in body.data.vertices)}
        if a.hair:
            hair_for(p,rig,c,lod,json.loads(Path(a.hair_config).read_text()) if a.hair_config else None)
            if lod!=2:attach_face(p,rig,c)
        path=out/f"mannequin_lod{lod}.glb"
        # Scene contains only rig and meshes at export; no lights/cameras in GLB.
        bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",export_animations=False,export_skins=True,export_morph=True,export_all_influences=False)
        info=glb_info(path);info.update({"lod":lod,"body_vertices":len(body.data.vertices),"body_faces":len(body.data.polygons),"body_morphs":targets,**weights})
        assert info["skins"] and info["joints"]>=53 and info["skinned_primitives"] and info["max_influences"]<=4 and info["weight_max_error"]<.00001
        report["lods"].append(info)
        (out/"report.json").write_text(json.dumps(report,indent=2))
        if a.render and lod==0:
            bpy.ops.wm.save_as_mainfile(filepath=str(out/"mannequin_source.blend"))
            render(out,p.height,a.threads,a.hair)
    report["lods"].sort(key=lambda x:x["lod"])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print("MANNEQUIN_V3_REPORT",json.dumps(report))
if __name__=="__main__":main()
