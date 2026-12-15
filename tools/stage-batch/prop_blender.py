import bpy,sys,json,math,random
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());kind=s["kind"]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,p,d):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
def cone(name,p,r1,r2,h):
    bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r1,radius2=r2,depth=h,location=p);bpy.context.object.name=name
def ball(name,p,d):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=p);o=bpy.context.object;o.name=name;o.scale=d
if kind=="crate":
    cube("wood_box",(0,0,.5),(1,1,1))
    for x in (-.46,.46):
        for y in (-.46,.46):cube("wood_brace",(x,y,.5),(.12,.12,1.05))
elif kind=="barrel":
    cone("wood_barrel",(0,0,.5),.42,.42,1)
    for z in (.15,.85):cone("metal_band",(0,0,z),.44,.44,.08)
elif kind=="tree":
    rng=random.Random(int(s.get("seed",17))); variant=s.get("variant","oak")
    h={"oak":5.8,"pine":8.5,"birch":7.0,"cedar":9.0,"willow":5.2}.get(variant,5.8)
    def branch(name,a,b,r):
        a,b=Vector(a),Vector(b);v=b-a
        bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=r,radius2=r*.35,depth=v.length,location=(a+b)/2)
        o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    cone("wood_stump",(0,0,.18),.28,.23,.36)
    # Continuous trunk rings instead of disconnected tapered cones.
    verts=[];faces=[];rings=15;sides=16
    for i in range(rings):
        t=i/(rings-1);z=.36+(h-.36)*t;rad=.24*(1-t)**.85+.012
        cx=.12*math.sin(t*4)*t;cy=.08*math.sin(t*7)*t
        for j in range(sides):
            a=j*math.tau/sides;r0=rad*(1+.08*math.sin(a*5+t*9))
            verts.append((cx+r0*math.cos(a),cy+r0*math.sin(a),z))
    for i in range(rings-1):
        for j in range(sides):
            k=(j+1)%sides;faces.append((i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j))
    faces.extend([tuple(reversed(range(sides))),tuple((rings-1)*sides+j for j in range(sides))])
    me=bpy.data.meshes.new("continuous_trunk");me.from_pydata(verts,[],faces);me.update()
    tr=bpy.data.objects.new("wood_trunk",me);bpy.context.collection.objects.link(tr)
    uv=me.uv_layers.new(name="BarkUV").data
    for p in me.polygons:
        for li in p.loop_indices:
            vi=me.loops[li].vertex_index;uv[li].uv=(vi%sides/sides,verts[vi][2]/1.5)
    for i in range(18):
        a=i*2.39996;z=h*(.35+.58*i/18)
        reach=(1.8 if variant in ("oak","willow") else 1.15)*(1-i/22)*rng.uniform(.8,1.2)
        tip=(math.cos(a)*reach,math.sin(a)*reach,z+(.2 if variant=="willow" else .65))
        branch("wood_trunk_branch",(0,0,z),tip,.075*(1-i/25))
        for j in range(3):
            a2=a+(j-1)*.65;twig=(tip[0]+.48*math.cos(a2),tip[1]+.48*math.sin(a2),tip[2]+rng.uniform(.15,.45))
            branch("wood_trunk_twig",tip,twig,.023)
        for j in range(7):
            p=tuple(t+rng.uniform(-.46,.46) for t in tip);size=rng.uniform(.24,.52)
            ball("leaf_cluster",p,(size,size,size*(.65 if variant in ("pine","cedar") else 1)))
elif kind=="rock":
    rng=random.Random(int(s.get("seed",31)))
    for i in range(int(s.get("pieces",3))):
        ball("stone_rock",(i*.32,0,.38),(.7*rng.uniform(.7,1.3),.65,.5))
        o=bpy.context.object
        for v in o.data.vertices:v.co*=rng.uniform(.78,1.18)
elif kind=="bush":
    rng=random.Random(int(s.get("seed",41)))
    for i in range(22):
        a=i*2.39996;r=rng.uniform(.1,.65);size=rng.uniform(.18,.36)
        ball("leaf_bush",(math.cos(a)*r,math.sin(a)*r,.2+rng.random()*.45),(size,size,size*.85))
else:raise ValueError(kind)
# Exportable PBR material variants; procedural color variation is baked into material slots.
from nature_textures import attach
def nature_material(name,color,roughness):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=roughness
    m.diffuse_color=(*color,1);key="leaf" if name.startswith("leaf") else "stone" if name.startswith("stone") else {"bark":"bark","charred":"charred","frozen":"ice","snow":"snow"}.get(name);
    if key:
        if key=="leaf":key={"spring":"leaf_spring","autumn":"leaf_autumn","winter":"leaf_winter"}.get(s.get("season"),"pine" if s.get("variant") in ("pine","cedar") else "leaf")
        if key=="bark" and s.get("variant")=="birch":key="birch"
        attach(m,key)
    return m
if kind in ("tree","rock","bush"):
    season=s.get("season","summer")
    palette={"spring":(.25,.48,.08),"summer":(.08,.24,.035),"autumn":(.65,.22,.035),"winter":(.25,.32,.28)}
    base=palette.get(season,palette["summer"])
    leaf=[nature_material("leaf_"+season+"_"+str(i),tuple(min(1,v*k) for v in base),.85) for i,k in enumerate((.65,.85,1,1.2,1.4))]
    bark=nature_material("bark",(.45,.42,.35) if s.get("variant")=="birch" else (.19,.09,.035),.96)
    stone=[nature_material("stone_"+str(i),(.22+i*.045,.23+i*.04,.24+i*.035),.92) for i in range(5)]
    for i,o in enumerate(bpy.context.scene.objects):
        if o.type!="MESH":continue
        if o.name.startswith("leaf"):
            o.data.materials.append(leaf[i%5])
            for p in o.data.polygons:p.use_smooth=True
        elif o.name.startswith("wood"):
            o.data.materials.append(bark)
            for p in o.data.polygons:p.use_smooth=True
        elif o.name.startswith("stone"):
            for m in stone:o.data.materials.append(m)
            for p in o.data.polygons:p.material_index=(p.index*17+i)%5
    for o in list(bpy.context.scene.objects):
        if o.type=="MESH" and not o.data.uv_layers:
            uv=o.data.uv_layers.new(name="NaturalUV").data
            for p in o.data.polygons:
                for li in p.loop_indices:
                    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv[li].uv=(v.x+v.y*.35,v.z+v.y*.25)
    for label,col in [("charred",(.035,.025,.02)),("frozen",(.55,.75,.88)),("snow",(.88,.92,.95))]:
        nature_material(label,col,.75).use_fake_user=True
# Preview destruction as a named animation, retaining a stationary stump.
from mathutils import Matrix
if kind=="tree":
    pivot=bpy.data.objects.new("tree_fall_pivot",None);bpy.context.collection.objects.link(pivot);pivot.location=(0,0,.36)
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(("wood_trunk","leaf_cluster")):
            world=o.matrix_world.copy();o.parent=pivot;o.matrix_world=world
    pivot["damage_target"]="trunk";pivot["collision_update"]="fallen"
    for frame,angle in ((1,0),(12,0),(45,math.pi/2),(55,math.pi/2)):
        pivot.rotation_euler.y=angle;pivot.keyframe_insert(data_path="rotation_euler",frame=frame)
    pivot.animation_data.action.name="tree_fall"
    bpy.context.scene.frame_set(1)
elif kind in ("crate","barrel","rock","bush"):
    for i,o in enumerate(list(bpy.context.scene.objects)):
        if o.type!="MESH":continue
        origin=o.location.copy()
        for frame,factor in ((1,0),(12,0),(35,1)):
            a=i*2.39996;o.location=origin+__import__("mathutils").Vector((math.cos(a)*factor*.7,math.sin(a)*factor*.7,-origin.z*factor*.65))
            o.keyframe_insert(data_path="location",frame=frame)
        o.animation_data.action.name="damage_preview_"+str(i)
    bpy.context.scene.frame_set(1)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"prop-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"prop-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"limitations":["provisional geometry","not measured from original","destruction preview only; runtime collision not integrated"]}))
