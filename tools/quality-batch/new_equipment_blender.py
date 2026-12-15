"""New job-specific wearable and weapon design candidates. No automatic rig adoption."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stage-batch"))
from shared_surface import material
jobs,out=map(Path,sys.argv[sys.argv.index("--")+1:]);out.mkdir(parents=True,exist_ok=True)
materials={}
def mat(family,variant=0):
    key=(family,variant)
    if key not in materials:
        if (family,0) not in materials:materials[(family,0)]=material(family,512)[0]
        m=materials[(family,0)]
        if variant:
            m=m.copy();m.name=family+"_job_"+str(variant)
            bs=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            # Shared physical maps, only material identity/geometry varies.
            m.diffuse_color=(*[(.35+.06*((variant+i*3)%8)) for i in range(3)],1)
        materials[key]=m
    return materials[key]
def tag(o,n,fam,mount,variant=0):
    o.name=n;o["mount"]=mount;o["candidate"]=True;o.data.materials.append(mat(fam,variant))
    return o
def tube(n,a,b,r0,r1,fam,mount,variant=0):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=r0,radius2=r1,depth=d.length,location=(a+b)*.5)
    o=bpy.context.object;o.rotation_euler=d.to_track_quat("Z","Y").to_euler();return tag(o,n,fam,mount,variant)
def box(n,pos,size,fam,mount,variant=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=bpy.context.object;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return tag(o,n,fam,mount,variant)
def shell(n,sections,fam,mount,variant=0,center=(0,0,0),arc=math.tau):
    vertices=[];faces=[];N=32
    for z,rx,ry in sections:
        for i in range(N+1):
            a=-arc/2+arc*i/N;vertices.append((center[0]+rx*math.sin(a),center[1]+ry*math.cos(a),center[2]+z))
    for j in range(len(sections)-1):
        for i in range(N):a=j*(N+1)+i;faces.append((a,a+1,a+N+2,a+N+1))
    mesh=bpy.data.meshes.new(n);mesh.from_pydata(vertices,[],faces);mesh.update();o=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(o)
    uv=mesh.uv_layers.new(name="GarmentUV").data
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi=mesh.loops[li].vertex_index;uv[li].uv=((vi%(N+1))/N,(vi//(N+1))/max(1,len(sections)-1))
    for p in mesh.polygons:p.use_smooth=True
    mod=o.modifiers.new("Physical shell thickness","SOLIDIFY");mod.thickness=.008
    return tag(o,n,fam,mount,variant)
def weapon(kind,seed):
    m="hand_r";metal="metal"
    if kind in ("none","fist","fists","unarmed"):return
    if kind in ("bow","crossbow"):
        points=[(.11*math.sin(i*math.pi/14),0,.06+i*.075) for i in range(15)]
        for a,b in zip(points,points[1:]):tube("bow_limb",a,b,.016,.014,"wood",m)
        tube("bow_string",points[0],points[-1],.002,.002,"fabric",m)
    elif kind in ("staff","healing_staff","focus","spear","polearm"):
        tube("shaft",(0,0,-.22),(0,0,1.24),.026,.018,"wood",m)
        if kind in ("spear","polearm"):tube("spear_tip",(0,0,1.24),(0,0,1.52),.043,0,metal,m)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.065,location=(0,0,1.27));tag(bpy.context.object,"focus_crystal","glass",m,seed)
            for z in (.08,1.1,1.19):tube("metal_binding",(0,0,z),(0,0,z+.045),.034,.034,metal,m)
    elif kind in ("axe","hammer","mace","tool","sickle"):
        tube("tool_shaft",(0,0,-.1),(0,0,.65),.025,.024,"wood",m)
        if kind in ("axe","sickle"):box("tool_head",(.095,0,.61),(.24,.04,.18),metal,m)
        else:box("tool_head",(0,0,.64),(.26,.11,.13),metal,m)
    elif kind in ("ranged","gun","rifle","gunner"):
        box("wood_stock",(0,0,.18),(.07,.10,.47),"wood",m);tube("barrel",(0,0,.24),(0,0,.95),.022,.018,metal,m);box("receiver",(0,0,.29),(.075,.095,.24),metal,m)
    elif kind in ("book","coins","pouch","lute","knife","dagger","short_blade","shortsword","katana","sword","guard","twinblade"):
        if kind in ("book","coins","pouch","lute"):box("job_accessory",(0,0,.18),(.19,.07,.26),"leather",m)
        else:
            length=.30 if kind in ("knife","dagger","short_blade") else .72
            tube("grip",(0,0,-.10),(0,0,.08),.022,.022,"leather",m)
            box("crossguard",(0,0,.09),(.17,.05,.025),metal,m)
            # Four-sided tapered blade, flattened via mesh scale.
            blade=tube("blade",(0,0,.11),(0,0,.11+length),.035,0,metal,m);blade.scale.y=.18
    else:return
def build(j):
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    id=j["id"];seed=1+int(hashlib.sha256(id.encode()).hexdigest()[:4],16)%8
    family="metal" if j.get("material")=="steel" else "leather" if j.get("material")=="leather" else "fabric"
    style=j.get("shell","tunic");long=style in ("robe","apron");r=.21+seed*.002
    shell("chest",[(1.03,.16,.105),(1.16,r,.13),(1.39,r*1.13,.14),(1.49,.11,.10)],family,"spine_01",seed)
    shell("waist",[(.94,.18,.12),(1.04,.17,.11),(1.10,.17,.11)],"leather","spine_03",seed)
    shell("lower_garment",[(.43 if long else .72,.29 if long else .22,.18),(.92,.20,.14),(1.03,.17,.11)],"fabric","hips",seed)
    for s,label in [(-1,"l"),(1,"r")]:
        tube("upper_sleeve_"+label,(s*.24,0,1.36),(s*.38,0,1.18),.09,.075,family,"upperarm_"+label,seed)
        tube("bracer_"+label,(s*.38,0,1.18),(s*.49,0,.99),.073,.052,"leather" if family!="metal" else "metal","lowerarm_"+label,seed)
        shell("greave_"+label,[(.13,.07,.075),(.42,.095,.10),(.49,.09,.09)],"leather","calf_"+label,seed,center=(s*.09,0,0))
        box("boot_"+label,(s*.09,-.035,.085),(.14,.25,.17),"leather","foot_"+label,seed)
        box("glove_"+label,(s*.52,0,.95),(.09,.075,.13),"leather","hand_"+label,seed)
        if family=="metal":shell("pauldron_"+label,[(1.29,.12,.12),(1.43,.14,.12),(1.49,.08,.08)],"metal","upperarm_"+label,seed,center=(s*.26,0,0),arc=math.pi)
    box("belt_buckle",(0,-.12,1.03),(.075,.025,.055),"metal","spine_03")
    kind=j.get("equipment",{}).get("weapon") or "none"
    if kind=="none":kind={"spear":"spear","ranged":"rifle","hammer":"hammer","axe":"axe","dagger":"dagger","bow":"bow","staff":"staff","sword":"sword"}.get(j.get("motionSet"),"none")
    weapon(kind,seed)
    if j.get("equipment",{}).get("shield") not in (None,"none"):
        shell("shield",[(0,.18,.05),(.28,.24,.05),(.54,.18,.05)],"metal","hand_l",seed,center=(-.55,0,0),arc=math.pi)
    if kind=="bow":tube("quiver",(.22,.16,.85),(.22,.16,1.39),.075,.065,"leather","spine_03")
    # Blender primitives include UVs; PBR maps are shared within each candidate.
    path=out/(id+".glb");bpy.ops.export_scene.gltf(filepath=str(path.resolve()),export_format="GLB",export_extras=True)
    return {"id":id,"url":path.name,"shell":style,"weapon":kind,"parts":[o.name for o in bpy.context.scene.objects if o.type=="MESH"],"status":"design_candidate","rigFitVerified":False}
rows=[]
for j in json.loads(jobs.read_text()):
    try:rows.append(build(j))
    except Exception as e:rows.append({"id":j["id"],"status":"blocked","error":str(e)})
    (out/"new-equipment-master.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print("JOB SET",rows[-1]["id"],rows[-1]["status"],flush=True)
if any(r["status"]=="blocked" for r in rows):raise RuntimeError("Equipment generation failed")
