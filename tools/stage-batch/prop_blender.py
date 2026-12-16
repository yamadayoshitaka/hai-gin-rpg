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
    # Individual bent leaf blades / needle sprays instead of solid leaf-cluster balls.
    leaf_verts=[];leaf_faces=[];leaf_uv=[];leaf_material=[]
    conifer=variant in ("pine","cedar")
    def blade(center,length,width,heading,tilt,shade):
        p=Vector(center);u=Vector((math.cos(heading),math.sin(heading),tilt)).normalized()
        v=u.cross(Vector((0,0,1)))
        if v.length<.01:v=Vector((1,0,0))
        v.normalize();v.rotate(__import__("mathutils").Quaternion(u,rng.uniform(-.9,.9)))
        n=u.cross(v).normalized();k=len(leaf_verts)
        for t,w,curve in ((-.5,0,0),(-.16,.5,.08),(.22,.36,.12),(.5,0,0),(.22,-.36,.12),(-.16,-.5,.08)):
            leaf_verts.append(tuple(p+u*(t*length)+v*(w*width)+n*(curve*length)))
            leaf_uv.append((t+.5,w+.5))
        leaf_verts.append(tuple(p+n*(.16*length)));leaf_uv.append((.5,.5))
        for i in range(6):
            leaf_faces.append((k+6,k+i,k+(i+1)%6));leaf_material.append(shade)
    count=26 if conifer else 21
    for i in range(count):
        a=i*2.39996;t=i/(count-1);z=h*(.23+.71*t) if conifer else h*(.31+.61*t)
        profile=(1-t)**.82 if conifer else (.52+.48*math.sin(t*math.pi))*(1-.42*t)
        reach=(2.2 if variant=="cedar" else 1.85 if conifer else 2.3 if variant in ("oak","willow") else 1.62)*profile*rng.uniform(.85,1.15)+.1
        lift=.12 if conifer else -.16 if variant=="willow" else .55
        start=Vector((0,0,z));tip=Vector((math.cos(a)*reach,math.sin(a)*reach,z+lift))
        branch("wood_trunk_branch",start,tip,.075*(1-.64*t))
        for j in range(5):
            u=.22+j*.18;origin=start.lerp(tip,u);a2=a+(1 if j%2 else -1)*rng.uniform(.65,1.22)
            length=rng.uniform(.35,.65)*(1-.48*t);twig=origin+Vector((length*math.cos(a2),length*math.sin(a2),-.24 if variant=="willow" else .12))
            branch("wood_trunk_twig",origin,twig,.016*(1-.3*t))
            for k in range(24 if conifer else 13):
                a3=a2+rng.uniform(-1.5,1.5);p=origin.lerp(twig,rng.uniform(.24,1))+Vector((rng.uniform(-.13,.13),rng.uniform(-.13,.13),rng.uniform(-.10,.13)))
                l=rng.uniform(.09,.17) if conifer else rng.uniform(.13,.24)
                blade(p,l,l*(.10 if conifer else .24 if variant=="willow" else .52),a3,rng.uniform(-.8,.8),rng.randrange(5))
    me=bpy.data.meshes.new("individual_leaves");me.from_pydata(leaf_verts,[],leaf_faces);me.update()
    foliage=bpy.data.objects.new("leaf_cluster_individual_blades",me);bpy.context.collection.objects.link(foliage)
    uv=me.uv_layers.new(name="LeafUV").data
    for poly in me.polygons:
        for li in poly.loop_indices:uv[li].uv=leaf_uv[me.loops[li].vertex_index]
    foliage["leaf_material_indices"]=leaf_material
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
elif kind=="concept":
    family=s["family"];i=int(s["index"]);key=s["id"]
    def legs(w,d,h=.72):
        for x in (-w*.4,w*.4):
            for y in (-d*.38,d*.38):cube("wood_leg",(x,y,h/2),(.12,.12,h))
    def table(w,d,h):
        legs(w,d,h-.09);cube("wood_table_top",(0,0,h-.045),(w,d,.09))
        for y in (-d*.36,d*.36):cube("wood_table_apron",(0,y,h-.15),(w*.83,.065,.13))
        for x in (-w*.39,w*.39):cube("wood_table_apron",(x,0,h-.15),(.065,d*.72,.13))
    def shelf(w,h,levels):
        for x in (-w/2,w/2):cube("wood_shelf_side",(x,0,h/2),(.09,.46,h))
        cube("wood_shelf_back",(0,.22,h/2),(w,.07,h))
        for j in range(levels):
            z=.12+j*(h-.18)/max(1,levels-1)
            cube("wood_shelf_board",(0,0,z),(w,.48,.075))
            cube("wood_shelf_edge",(0,-.235,z),(w,.035,.095))
        for x in (-w/2,w/2):cube("wood_shelf_foot",(x,0,.045),(.13,.49,.09))
    if family=="furniture":
        if i==0:table(1.65,.9,.8)
        elif i==1:
            table(1.4,.75,.78)
            for x in (-.45,.45):cube("wood_desk_drawer",(x,-.28,.65),(.42,.32,.16));cube("metal_drawer_handle",(x,-.46,.65),(.12,.04,.05))
        elif i==2:shelf(1.15,1.7,5)
        elif i in (3,4):
            w=.52 if i==3 else 1.65;table(w,.48,.48);cube("wood_chair_back",(0,.21,.80),(w,.09,.65))
            for x in (-w*.43,w*.43):cube("wood_back_post",(x,.21,.68),(.08,.09,.70))
        elif i==5:
            table(1.15,2,.42);cube("fabric_mattress",(0,0,.53),(1.08,1.9,.22));cube("wood_headboard",(0,.96,.68),(1.18,.09,1.1));cube("fabric_pillow",(0,.68,.70),(.64,.38,.15))
        elif i==6:
            shelf(1.25,1.9,3)
            for x in (-.31,.31):cube("wood_cabinet_door",(x,-.25,.95),(.60,.08,1.70));cube("metal_door_handle",(x*.2,-.31,.95),(.06,.06,.16))
        elif i==7:
            cube("wood_chest_body",(0,0,.31),(.88,.52,.62));cube("wood_chest_lid",(0,0,.66),(.91,.56,.12))
            for x in (-.32,.32):cube("metal_chest_strap",(x,-.27,.36),(.09,.045,.70))
            cube("metal_chest_lock",(0,-.29,.61),(.14,.055,.16))
            for x in (-.30,.30):cube("metal_chest_hinge",(x,.275,.61),(.10,.045,.14))
        elif i==8:
            table(1.8,.7,1.05);cube("wood_counter_front",(0,.31,.53),(1.72,.09,.93))
            for x in (-.54,0,.54):cube("wood_counter_panel",(x,.365,.53),(.43,.035,.65))
        else:shelf(1.55,1.35,4)
    elif family=="lighting":
        h=[.28,.35,1.0,1.3,.65,2.4,1.8,.50,.85,1.65][i]
        cone("metal_lamp_base",(0,0,.055),.22,.18,.11);cone("metal_lamp_post",(0,0,h/2),.045,.035,h)
        count=3 if i==1 else 6 if i==6 else 1
        for j in range(count):
            a=j*math.tau/count;rr=.32 if count>1 else 0;x=rr*math.cos(a);y=rr*math.sin(a)
            if count>1:cube("metal_lamp_arm",(x/2,y/2,h),(.10+abs(x),.10+abs(y),.07))
            if i==3:cube("metal_wall_lamp_plate",(0,.24,h),(.22,.07,.32))
            if i==4:cone("metal_lantern_hanger",(x,y,h+.60),.018,.018,.38)
            if i==9:cube("metal_gate_lamp_bracket",(0,.15,h),(.19,.28,.10))
            if i in (0,1,2,8):
                cone("wax_candle",(x,y,h+.10),.055,.045,.2);ball("flame_candle",(x,y,h+.25),(.035,.035,.09))
            else:
                cube("glass_lantern_body",(x,y,h+.16),(.20,.20,.30))
                for dx in (-.115,.115):
                    for dy in (-.115,.115):cube("metal_lantern_frame",(x+dx,y+dy,h+.16),(.028,.028,.35))
                cone("metal_lantern_cap",(x,y,h+.36),.19,.035,.12)
                cube("metal_lantern_base",(x,y,h-.015),(.26,.26,.055))
    elif family=="garden":
        if i in (0,1,6):
            w=1.4 if i==1 else .75;cube("stone_planter_base",(0,0,.10),(w,.72,.20))
            for x in (-w/2,w/2):cube("stone_planter_wall",(x,0,.30),(.12,.72,.45))
            for y in (-.36,.36):cube("stone_planter_wall",(0,y,.30),(w,.12,.45))
            cube("soil_planter",(0,0,.40),(w-.16,.50,.10))
            for j in range(7):
                x=(j-3)*w/8;ball("foliage_leaf",(x,0,.56),(.13,.16,.24 if i==6 else .13))
                if i==1:ball("fabric_flower",(x,0,.71),(.09,.09,.06))
        elif i in (2,5,9):
            r=.8 if i==2 else .56;cone("stone_basin_base",(0,0,.12),r,r,.24)
            for j in range(16):
                a=j*math.tau/16;x=r*.92*math.cos(a);y=r*.92*math.sin(a)
                cube("stone_basin_rim",(x,y,.38),(.19,.19,.38))
            cone("water_basin",(0,0,.28),r*.78,r*.78,.035)
            if i==2:
                cone("stone_fountain_column",(0,0,.64),.13,.10,.75);cone("stone_fountain_bowl",(0,0,1.0),.36,.40,.12)
                cone("water_fountain_upper",(0,0,1.065),.30,.30,.018)
            if i==5:
                for x in (-.57,.57):cube("wood_well_post",(x,0,.94),(.12,.12,1.8))
                cube("wood_well_beam",(0,0,1.80),(1.32,.15,.15))
                cone("wood_well_axle",(0,0,1.40),.055,.055,.85)
                bpy.context.object.rotation_euler.y=math.pi/2
                cone("metal_well_rope",(0,0,.95),.014,.014,.75)
        elif i==3:
            cube("stone_bench_seat",(0,0,.44),(1.55,.48,.14))
            for x in (-.53,.53):cube("stone_bench_leg",(x,0,.20),(.24,.40,.40))
        elif i==4:
            cube("stone_statue_plinth",(0,0,.23),(.62,.62,.46));ball("stone_statue_body",(0,0,1.0),(.22,.17,.55));ball("stone_statue_head",(0,0,1.62),(.14,.14,.18))
        elif i==7:cone("stone_column",(0,0,.8),.26,.20,1.6);cone("stone_column_cap",(0,0,1.64),.34,.31,.13)
        else:cone("stone_sundial_column",(0,0,.4),.18,.13,.8);cone("stone_sundial_plate",(0,0,.84),.4,.4,.09);cube("metal_sundial_needle",(0,0,.96),(.24,.035,.20))
    elif family=="shop":
        if i in (0,2,3,4,5,6,7):
            shelf(1.25,1.5,3 if i in (3,4) else 4)
            for j in range(4):
                x=(j-1.5)*.26
                if i==3:cube("metal_weapon_blade",(x,-.18,.83),(.065,.035,.75));cube("wood_weapon_grip",(x,-.18,.38),(.06,.06,.17))
                elif i==4:ball("wood_shield",(x,-.22,.95),(.115,.055,.23))
                elif i==5:cone("glass_bottle",(x,-.10,.55),.075,.05,.27)
                elif i==6:cone("fabric_roll",(x,-.10,.60),.085,.085,.42)
                elif i==2:cube("wood_goods_crate",(x,-.07,.52),(.23,.30,.25));cube("wood_crate_brace",(x,-.23,.52),(.06,.03,.28))
                elif i==7:
                    cone("wood_goods_basket",(x,-.07,.55),.12,.09,.25);cone("wood_basket_rim",(x,-.07,.68),.13,.13,.045)
                else:cone("ceramic_goods_jar",(x,-.07,.55),.105,.075,.27)
        else:
            table(1.2,.65,.85 if i==8 else .92)
            if i==8:
                cone("metal_scale_pillar",(0,0,1.0),.045,.035,.33);cube("metal_scale_beam",(0,0,1.17),(.62,.045,.045))
                for x in (-.28,.28):cone("metal_scale_pan",(x,0,.98),.14,.14,.04)
    else:raise ValueError(family)
    for ob in bpy.context.scene.objects:
        if ob.type=="MESH":ob["damageable"]=True;ob["damage_group"]=key;ob["furniture_assembly"]=key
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
            if "leaf_material_indices" in o:
                for m in leaf:m.use_backface_culling=False;o.data.materials.append(m)
                slots=o["leaf_material_indices"]
                for p in o.data.polygons:p.material_index=int(slots[p.index])
                del o["leaf_material_indices"]
            else:o.data.materials.append(leaf[i%5])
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
    for frame,angle in ((1,0),(12,0),(22,.12),(32,.48),(45,math.pi/2),(55,math.pi/2)):
        pivot.rotation_euler.y=angle;pivot.keyframe_insert(data_path="rotation_euler",frame=frame)
    pivot.animation_data.action.name="tree_fall"
    bpy.context.scene.frame_set(1)
elif kind in ("crate","barrel","rock","bush"):
    for i,o in enumerate(list(bpy.context.scene.objects)):
        if o.type!="MESH":continue
        origin=o.location.copy();rotation=o.rotation_euler.copy()
        for frame,factor in ((1,0),(12,0),(20,.45),(35,1),(48,1)):
            a=i*2.39996;o.location=origin+__import__("mathutils").Vector((math.cos(a)*factor*.7,math.sin(a)*factor*.7,-origin.z*factor*.65+.25*4*factor*(1-factor)))
            o.keyframe_insert(data_path="location",frame=frame)
            o.rotation_euler=(rotation.x+factor*.65*math.cos(a),rotation.y+factor*.65*math.sin(a),rotation.z+factor*.35)
            o.keyframe_insert(data_path="rotation_euler",frame=frame)
        o.animation_data.action.name="damage_preview_"+str(i)
    bpy.context.scene.frame_set(1)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"prop-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"prop-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"limitations":["provisional geometry","not measured from original","destruction preview only; runtime collision not integrated"]}))
