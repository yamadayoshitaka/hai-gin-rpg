import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from castle_design_validate import validate
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());errors=validate(s)
if errors:raise ValueError(errors)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,c,d,g):
    # Direct mesh creation avoids operator-driven scene-wide dependency updates.
    a,b,h=(v/2 for v in d)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-a,-b,-h),(a,-b,-h),(a,b,-h),(-a,b,-h),(-a,-b,h),(a,-b,h),(a,b,h),(-a,b,h)],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=c;o.parent=g
    return o
W,original_D=s["footprint"];D=original_D+14;groups={}
roof_z=s["floors"][-1]["z"];hall_z=next(f["z"] for f in s["floors"] if any(r["id"]=="grand_hall" for r in f["rooms"]))
for f in s["floors"]:
    z=f["z"];h=f["height"];g=bpy.data.objects.new("floor_"+str(len(groups)),None);bpy.context.collection.objects.link(g);groups[z]=g;g["floor_elevation"]=z;g["floor_label"]={-8:"B2",-4:"B1",0:"1F",5:"2F",10:"3F",14:"4F",18:"5F",22:"6F",27:"Roof"}.get(z,str(z))
    holes=([[15,original_D,18,12]] if z>0 else [])+([[W-9.2,original_D+4.8,2.4,2.4]] if z>-8 else [])+f.get("voids",[])+[t["rect"] for t in s["stairs"] if t["to"]==z]
    xs=sorted({0,W,*[v for x,y,w,d in holes for v in (x,x+w)]});ys=sorted({0,D,*[v for x,y,w,d in holes for v in (y,y+d)]})
    for a,b in zip(xs,xs[1:]):
        for c,e in zip(ys,ys[1:]):
            if any(x<(a+b)/2<x+w and y<(c+e)/2<y+d for x,y,w,d in holes):continue
            cube("stone_floor",((a+b)/2,(c+e)/2,z-.2),(b-a,e-c,.4),g)
    if z==roof_z:continue
    for xx in range(3,int(W)-2,6):
        if abs(xx-W/2)<4:continue
        cube("stone_facade_buttress",(xx,.02,z+h/2),(.65,.85,h),g)
        cube("stone_facade_capital",(xx,-.12,z+h-.25),(.95,1.05,.35),g)
    for x in (.25,W-.25):
        edges=[0]+[v for yy in range(5,int(D)-3,5) for v in (yy-.65,yy+.65)]+[D]
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            if i%2==0:cube("stone_outer_wall",(x,(a+b)/2,z+h/2),(.5,b-a,h),g)
            else:
                cube("stone_window_sill",(x,(a+b)/2,z+.55),(.5,b-a,1.1),g)
                cube("stone_window_lintel",(x,(a+b)/2,z+(h+3)/2),(.5,b-a,h-3),g)
                for yy in (a+.1,(a+b)/2,b-.1):cube("metal_window_bar",(x,yy,z+2.05),(.09,.08,1.9),g)
    for i in range(math.ceil(W/3)):
        a=i*3;b=min(W,a+3)
        cube("stone_north_wall",((a+b)/2,D-.25,z+h/2),(b-a,.5,h),g)
    for a,b in ((0,W/2-2.5),(W/2+2.5,W)) if z==0 else ((0,19),(21,W)) if z in (5,14,22) else ((0,W),):
        for i in range(math.ceil((b-a)/3)):
            aa=a+i*3;bb=min(b,aa+3)
            cube("stone_south_wall",((aa+bb)/2,.25,z+h/2),(bb-aa,.5,h),g)
    if z in (5,14,22):
        cube("stone_balcony_lintel",(20,.25,z+(h+2.5)/2),(2,.5,h-2.5),g)
    if z==0:cube("stone_gate_lintel",(W/2,.25,4.5),(5,.5,1),g)
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"]
        for yy in (y,y+d):cube("stone_room_wall",(x+w/2,yy,z+h/2),(w,.2,h),g)
        if x<12:
            cube("stone_room_wall",(x,y+d/2,z+h/2),(.2,d,h),g)
            for a,b in ((y,y+d/2-.8),(y+d/2+.8,y+d)):
                if b>a:cube("stone_room_wall",(x+w,(a+b)/2,z+h/2),(.2,b-a,h),g)
        else:cube("stone_room_wall",(x+w,y+d/2,z+h/2),(.2,d,h),g)
        if x>=12:
            for a,b in ((y,y+d/2-.8),(y+d/2+.8,y+d)):
                if b>a:cube("stone_room_wall",(x,(a+b)/2,z+h/2),(.2,b-a,h),g)
for t in s["stairs"]:
    x,y,w,d=t["rect"];z=t["from"];rise=t["to"]-z;n=math.ceil(rise/.17);run=d-3
    for i in range(n):
        top=(i+1)*rise/n
        cube("stone_stair_step",(x+w/2,y+1.5+(i+.5)*run/n,z+top/2),(3,run/n+.002,top),groups[z])
    cube("stone_stair_departure_landing",(x+w/2,y+.75,z-.1),(3,1.5,.2),groups[z])
    for xx in (x+w/2-1.45,x+w/2+1.45):
        for i in range(0,n,3):cube("stone_baluster",(xx,y+1.5+(i+.5)*run/n,z+(i+1)*rise/n+.45),(.14,.14,.9),groups[z])
g=groups[hall_z]
hall_before=set(bpy.context.scene.objects)
for x in (12.5,35.5):
    for y in (7,13,19,25):cube("stone_grand_column",(x,y,5),(.9,.9,10),g)
cube("fabric_grand_carpet",(24,16,.025),(5,22,.05),g)
cube("stone_throne_dais",(24,27,.25),(6,3,.5),g)
cube("wood_throne_seat",(24,27,.95),(1.4,1.2,.35),g)
for tx in (23.45,24.55):
    for ty in (26.55,27.45):
        cube("wood_throne_leg",(tx,ty,.6375),(.18,.18,.275),g)
cube("wood_throne_back",(24,27.5,1.85),(1.4,.25,2),g)
for x in (23.3,24.7):cube("wood_throne_arm",(x,27,1.35),(.2,1.2,.2),g)
# Castle-specific exterior and hall assemblies.
def cylinder(name,c,r,depth,g,vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=c)
    o=bpy.context.object;o.name=name;o.parent=g;return o
def small_lathe(name,c,profile,g,segments=32):
    verts=[(rad*math.cos(i*math.tau/segments),rad*math.sin(i*math.tau/segments),h) for rad,h in profile for i in range(segments)]
    faces=[(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i) for j in range(len(profile)-1) for i in range(segments)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.parent=g;o.location=c
    for p in mesh.polygons:p.use_smooth=True
    return o
def beam(name,a,b,width,g):
    from mathutils import Vector
    a,b=Vector(a),Vector(b);v=b-a
    o=cube(name,(a+b)/2,(width,width,v.length),g)
    o.rotation_mode="QUATERNION";o.rotation_quaternion=v.to_track_quat("Z","Y");return o
hall_initial=[o for o in bpy.context.scene.objects if o not in hall_before]
roof=groups[roof_z]
for x in (0,W):
    for y in (0,D):
        for k in range(32):
            a=k*math.tau/32;bb=(k+1)*math.tau/32
            inward=math.atan2(D/2-y,W/2-x)
            delta=abs(math.atan2(math.sin(a-inward),math.cos(a-inward)))
            for base,height in [(f["z"],4 if f["z"]==roof_z else f["height"]) for f in s["floors"] if f["z"]>=0]:
                opening=delta<.36 and base<roof_z
                low=base+(2.5 if opening else 0)
                top=base+height
                o=cube("stone_tower_wall",(x+3.2*math.cos(a),y+3.2*math.sin(a),(low+top)/2),(.68,.45,top-low),groups[base])
                o.rotation_euler.z=a+math.pi/2
        for base in [f["z"] for f in s["floors"] if f["z"]>=0]:
            cylinder("stone_tower_floor",(x,y,base-.15),3.0,.3,groups[base])
        cylinder("stone_tower_crown",(x,y,roof_z+3.8),3.6,.6,roof)
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=3.65,radius2=.12,depth=6,location=(x,y,roof_z+8))
        spire=bpy.context.object;spire.name="roof_tower_spire";spire.parent=roof
        cylinder("metal_spire_finial",(x,y,roof_z+11.4),.09,1.2,roof)
        for zz in [f["z"] for f in s["floors"] if f["z"]>0]:
            for k in range(32):
                a=k*math.tau/32;bb=(k+1)*math.tau/32
                beam("stone_tower_cornice",(x+3.38*math.cos(a),y+3.38*math.sin(a),zz),(x+3.38*math.cos(bb),y+3.38*math.sin(bb),zz),.25,roof)
        for i in range(12):
            a=i*math.tau/12
            cube("stone_tower_merlon",(x+3.15*math.cos(a),y+3.15*math.sin(a),roof_z+4.5),(.8,.8,1.2),roof)
# Roof edge uses metal guards only; tower crowns retain masonry merlons.
# Grand hall arches and column capitals.
hall_before=set(bpy.context.scene.objects)
for y in (7,13,19,25):
    for x in (12.5,35.5):
        cylinder("stone_column_capital",(x,y,8.7),.75,.45,g)
        cylinder("stone_column_base",(x,y,.25),.75,.5,g)
    for i in range(24):
        a=math.pi*i/24;b=math.pi*(i+1)/24
        beam("stone_grand_arch",(24+11.5*math.cos(a),y,6+3.6*math.sin(a)),(24+11.5*math.cos(b),y,6+3.6*math.sin(b)),.42,g)
for y in (10,19):
    fixture_before=set(bpy.context.scene.objects)
    beam("metal_chandelier_chain",(24,y,10),(24,y,7),.08,g)
    for i in range(12):
        a=i*math.tau/12;b=(i+1)*math.tau/12
        beam("metal_chandelier_ring",(24+1.5*math.cos(a),y+1.5*math.sin(a),7),(24+1.5*math.cos(b),y+1.5*math.sin(b),7),.09,g)
        cx=24+1.5*math.cos(a);cy=y+1.5*math.sin(a)
        cylinder("wax_candle",(cx,cy,7.25),.065,.4,g,24)
        cylinder("metal_candle_holder",(cx,cy,7.035),.115,.045,g,24)
        cylinder("charcoal_candle_wick",(cx,cy,7.47),.009,.045,g,8)
        small_lathe("flame_candle",(cx,cy,7.49),[(.001,0),(.025,.025),(.018,.065),(.001,.11)],g,12)
        for k in range(3):
            t=k*math.tau/3;cylinder("wax_candle_drip",(cx+.058*math.cos(t),cy+.058*math.sin(t),7.38-k*.025),.018,.12+k*.03,g,10)
    for fixture in set(bpy.context.scene.objects)-fixture_before:
        fixture["damage_group"]=f"chandelier_{y}"
for x in (14,34):
    cube("fabric_royal_banner",(x,28.8,5.8),(1.8,.06,4),g)
    beam("metal_banner_rod",(x-1.1,28.8,7.9),(x+1.1,28.8,7.9),.1,g)
for x in (22,26):
    for y in (26,28.5):cylinder("wood_canopy_post",(x,y,2.1),.12,4.2,g)
cube("fabric_throne_canopy",(24,27.25,4.2),(4.4,3,.15),g)
for ob in hall_initial+[o for o in bpy.context.scene.objects if o not in hall_before]:
    if any(k in ob.name for k in ("throne","canopy","carpet","dais")):
        ob.location.z+=hall_z
    else:
        ob.location.z=hall_z+ob.location.z*.5
        ob.scale.z*=.5
# Handrails follow each stair flight.
for t in s["stairs"]:
    x,y,w,d=t["rect"];z=t["from"];rise=t["to"]-z
    for xx in (x+w/2-1.45,x+w/2+1.45):
        beam("stone_stair_handrail",(xx,y+1.5,z+.95),(xx,y+d-1.5,z+rise+.95),.15,groups[z])

# Room-specific furniture, placed along walls with central circulation.
def table(x,y,z,w,d,g):
    cube("wood_table_top",(x,y,z+.82),(w,d,.12),g)
    for dx in (-w*.4,w*.4):
        for dy in (-d*.4,d*.4):
            small_lathe("wood_table_leg",(x+dx,y+dy,z),[(.085,0),(.085,.06),(.055,.12),(.045,.36),(.075,.59),(.065,.72),(.08,.76)],g,12)
    for dy in (-d*.4,d*.4):cube("wood_table_apron",(x,y+dy,z+.69),(w*.8,.08,.14),g)
    for dx in (-w*.4,w*.4):cube("wood_table_apron",(x+dx,y,z+.69),(.08,d*.8,.14),g)
def shelf(x,y,z,g):
    for dx in (-.65,.65):cube("wood_bookcase_side",(x+dx,y,z+1.2),(.12,.55,2.4),g)
    for k in range(5):
        cube("wood_bookcase_shelf",(x,y,z+.2+k*.5),(1.3,.55,.09),g)
        for j in range(6):
            bx=x-.5+j*.19;bh=.24+.035*(j%3);bz=z+.245+k*.5+bh/2
            cube("fabric_book_cover",(bx,y,bz),(.13,.36,bh),g)
            cube("paper_book_pages",(bx,y-.015,bz),(.105,.345,bh-.035),g)
            for dz in (-bh*.32,bh*.32):cube("metal_book_spine_trim",(bx,y+.183,bz+dz),(.125,.012,.014),g)
def hearth(x,y,z,g):
    for dx in (-.85,.85):cube("stone_fireplace_pier",(x+dx,y,z+.85),(.4,.75,1.7),g)
    cube("stone_fireplace_mantel",(x,y,z+1.8),(2.2,.95,.22),g)
    cube("stone_fireplace_back",(x,y+.32,z+.85),(1.6,.18,1.7),g)
for f in s["floors"]:
    z=f["z"];g0=groups[z]
    for room in f["rooms"]:
        x,y,w,d=room["rect"];role=room["id"]
        if role=="grand_hall":continue
        cube("wood_floor_inlay" if role in ("royal","library","council") else "stone_room_floor",(x+w/2,y+d/2,z+.025),(w-.4,d-.4,.04),g0)
        marker=bpy.data.objects.new("room_marker_"+role,None);bpy.context.collection.objects.link(marker);marker.parent=g0;marker.location=(x+w/2,y+d/2,z);marker["room_role"]=role;marker["room_width"]=w;marker["room_depth"]=d
        if not any(k in role for k in ("dungeon","prison","cell","toilet","bath")) and w>2.5 and d>2.5:
            color={"royal":"red","guest":"blue","library":"green","office":"blue","study":"green","council":"red","chapel":"purple","dining":"gold"}.get(role,"blue")
            cube("fabric_carpet_"+color,(x+w/2,y+d/2,z+.052),(min(w-2,5),min(d-2,7),.025),g0)
        # Wall-mounted props kept above furniture and outside door approaches.
        if w>4 and d>4 and role not in ("dungeon","toilet","bath"):
            ax=x+w*.5;ay=y+.36
            if role in ("armory","guard","training"):
                shield=cylinder("metal_wall_shield",(ax,ay,z+2.05),.38,.09,g0,24);shield.rotation_euler.x=math.pi/2
                cube("metal_shield_boss",(ax,ay+.07,z+2.05),(.16,.12,.16),g0)
                for side in (-1,1):
                    beam("metal_display_sword",(ax+side*.65,ay,z+1.65),(ax+side*.35,ay,z+2.55),.07,g0)
            elif role in ("library","study","office","council"):
                cube("wood_wall_map_frame",(ax,ay,z+2.1),(1.3,.12,.85),g0)
                cube("paper_wall_map",(ax,ay+.075,z+2.1),(1.16,.035,.71),g0)
            elif role in ("kitchen","dining"):
                cube("wood_wall_utensil_rack",(ax,ay,z+2.05),(1.4,.15,.12),g0)
                for j in range(4):
                    cube("metal_hanging_utensil",(ax-.45+j*.3,ay+.12,z+1.82),(.06,.07,.38),g0)
            elif role=="chapel":
                cube("wood_wall_cross_vertical",(ax,ay,z+2.1),(.16,.12,1.05),g0)
                cube("wood_wall_cross_horizontal",(ax,ay,z+2.3),(.65,.12,.15),g0)
            else:
                cube("wood_wall_art_frame",(ax,ay,z+2.1),(1.25,.12,.85),g0)
                cube("painting_wall_canvas",(ax,ay+.075,z+2.1),(1.1,.035,.70),g0)
        before=set(g0.children)
        if any(k in role for k in ("training","armory","guard")) and w>4 and d>4:
            for j in range(min(3,int((d-2)/2))):
                ax=x+1;ay=y+1.5+j*2
                cube("wood_armor_display_base",(ax,ay,z+.12),(.8,.8,.24),g0)
                cylinder("wood_armor_stand",(ax,ay,z+.8),.08,1.4,g0,12)
                small_lathe("metal_armor_breastplate",(ax,ay,z+1.05),[(.22,0),(.30,.15),(.34,.38),(.23,.55)],g0,24)
                for side in (-1,1):
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.19,location=(ax+side*.32,ay,z+1.52))
                    ob=bpy.context.object;ob.name="metal_armor_pauldron";ob.parent=g0
                small_lathe("metal_armor_helmet",(ax,ay,z+1.65),[(.20,0),(.23,.12),(.18,.25),(.001,.32)],g0,24)
                cube("metal_armor_visor",(ax,ay-.205,z+1.79),(.32,.075,.13),g0)
                cube("charcoal_armor_eye_slit",(ax,ay-.247,z+1.82),(.25,.012,.027),g0)
                for side in (-1,1):
                    for k in range(3):
                        small_lathe("metal_armor_arm_plate",(ax+side*.34,ay,z+1.18-k*.105),[(.105,0),(.13,.035),(.115,.13)],g0,16)
                    for k in range(3):
                        cube("metal_armor_skirt_plate",(ax+side*.13,ay-.16,z+1.02-k*.065),(.24,.12,.085),g0)
                for k in range(5):
                    cube("metal_armor_chest_rivet",(ax+(k-2)*.085,ay-.285,z+1.30),(.025,.025,.025),g0)
                cube("wood_training_dummy",(x+w-1,ay,z+.9),(.35,.35,1.6),g0)
                cube("wood_training_dummy_arms",(x+w-1,ay,z+1.35),(.25,1,.18),g0)
                cube("wood_training_shelter_post",(x+w-1,ay+.6,z+1.3),(.14,.14,2.6),g0)
                cube("wood_training_shelter_canopy",(x+w-1,ay,z+2.65),(1.4,1.5,.15),g0)

        if role=="kitchen":
            hearth(x+w-2,y+d-1,z,g0)
            table(x+w-2,y+4,z,2.5,1.2,g0)
            for j in range(4):cylinder("metal_cooking_pot",(x+w-1.3,y+7+j*.85,z+.95),.3,.45,g0)
            cube("wood_kitchen_counter",(x+w-1.3,y+8.3,z+.4),(1.2,4,.8),g0)
        elif role=="royal":
            cx=x+w-2;cy=y+d-3
            cube("wood_royal_bed",(cx,cy,z+.3),(2.2,3,.6),g0)
            cube("fabric_mattress",(cx,cy,z+.67),(2.1,2.9,.14),g0)
            cube("fabric_bed_cover",(cx,cy-.45,z+.78),(2.12,1.9,.08),g0)
            for dx in (-1,1):
                for dy in (-1.4,1.4):cylinder("wood_bed_post",(cx+dx,cy+dy,z+1.4),.1,2.8,g0)
            cube("fabric_bed_canopy",(cx,cy,z+2.8),(2.4,3.2,.12),g0)
            hearth(x+w-2,y+2,z,g0)
            table(x+w-2,y+6,z,1.6,.8,g0)
        elif role=="library":
            for j in range(4):shelf(x+w-1.2,y+2+j*2.5,z,g0)
            table(x+3,y+3,z,2,1,g0)
        elif role=="guard":
            table(x+w-2,y+3,z,2,1,g0)
            for j in range(5):
                yy=y+6+j*.8
                cube("wood_weapon_rack",(x+w-1,yy,z+.9),(.4,.55,1.8),g0)
                beam("metal_spear",(x+w-1,yy,z+.2),(x+w-1,yy,z+2.2),.07,g0)
        elif role=="storage":
            for j in range(5):cube("wood_storage_crate",(x+w-1.4,y+2+j*2,z+.5),(1.2,1.2,1),g0)
        elif role in ("toilet","bath","laundry"):
            # Stone basin with a recessed bowl formed by a bottom and four walls.
            cx=x+w-2;cy=y+2
            cube("stone_basin_pedestal",(cx,cy,z+.4),(.65,.65,.8),g0)
            cube("stone_basin_bottom",(cx,cy,z+.84),(1,.8,.12),g0)
            for dx in (-.45,.45):cube("stone_basin_rim",(cx+dx,cy,z+1),(.1,.8,.24),g0)
            for dy in (-.35,.35):cube("stone_basin_rim",(cx,cy+dy,z+1),(1,.1,.24),g0)
            if role=="toilet":
                cy=y+d-2
                cube("stone_latrine_base",(cx,cy,z+.23),(.85,.85,.46),g0)
                for dx in (-.36,.36):cube("wood_latrine_seat",(cx+dx,cy,z+.5),(.18,.85,.08),g0)
                for dy in (-.35,.35):cube("wood_latrine_seat",(cx,cy+dy,z+.5),(.55,.15,.08),g0)
                cube("wood_privacy_screen",(cx-1.2,cy,z+1.1),(.12,2,2.2),g0)
            else:
                cy=y+d-3
                cube("metal_bath_bottom",(cx,cy,z+.18),(1.3,2.4,.22),g0)
                for dx in (-.6,.6):cube("metal_bath_side",(cx+dx,cy,z+.55),(.12,2.4,.75),g0)
                for dy in (-1.15,1.15):cube("metal_bath_end",(cx,cy+dy,z+.55),(1.3,.12,.75),g0)
                table(x+2,y+2,z,1.6,.8,g0)
        elif role in ("wine","pantry","treasury"):
            for j in range(4):
                cy=y+2+j*2
                if role=="wine":
                    cylinder("wood_wine_barrel",(x+w-1.4,cy,z+.65),.55,1.3,g0)
                    for zz in (.2,1.05):cylinder("metal_barrel_band",(x+w-1.4,cy,z+zz),.57,.08,g0)
                else:
                    cube("wood_storage_chest",(x+w-1.4,cy,z+.4),(1.3,.85,.8),g0)
                    cube("metal_chest_lock",(x+w-1.4,cy-.44,z+.52),(.18,.06,.2),g0)
                    for dx in (-.48,.48):
                        cube("metal_chest_corner",(x+w-1.4+dx,cy-.435,z+.4),(.08,.035,.75),g0)
                        for dz in (.12,.4,.68):cube("metal_chest_rivet",(x+w-1.4+dx,cy-.46,z+dz),(.035,.025,.035),g0)
        elif role in ("dining","office","laboratory","study","dressing","guest","chapel","armory","dungeon"):
            cx=x+w/2;cy=y+d/2
            if role=="dining":
                table(cx,cy,z,min(w-3,7),1.5,g0)
                for j in range(4):
                    for side in (-1,1):
                        xx=cx-2.4+j*1.6;yy=cy+side*1.3
                        cube("wood_dining_bench",(xx,yy,z+.48),(1.2,.45,.12),g0)
                        for dx in (-.45,.45):cube("wood_bench_leg",(xx+dx,yy,z+.21),(.15,.4,.42),g0)
                        small_lathe("ceramic_dining_plate",(xx,cy+side*.45,z+.9),[(.001,0),(.12,0),(.19,.035),(.195,.05),(.18,.05),(.12,.018),(.001,.018)],g0)
                        small_lathe("metal_goblet",(xx+.26,cy+side*.45,z+.9),[(.001,0),(.065,0),(.065,.015),(.018,.025),(.018,.12),(.055,.15),(.07,.23),(.06,.23),(.045,.16),(.001,.145)],g0)
                        cube("metal_fork_handle",(xx-.25,cy+side*.45,z+.91),(.024,.16,.018),g0)
                        cube("metal_fork_head",(xx-.25,cy+side*.45+.085,z+.91),(.06,.035,.015),g0)
                        for k in range(4):cube("metal_fork_tine",(xx-.274+k*.016,cy+side*.45+.12,z+.91),(.009,.055,.012),g0)
                        cube("metal_knife_handle",(xx+.36,cy+side*.45-.07,z+.91),(.025,.12,.025),g0)
                        cube("metal_knife_blade",(xx+.36,cy+side*.45+.065,z+.91),(.035,.15,.009),g0)
                small_lathe("ceramic_vase",(cx,cy,z+.9),[(.001,0),(.12,0),(.16,.12),(.14,.28),(.065,.36),(.085,.40),(.07,.40),(.05,.35),(.10,.10),(.001,.025)],g0)
                small_lathe("ceramic_jar",(cx+.55,cy,z+.9),[(.001,0),(.13,0),(.19,.15),(.16,.29),(.10,.32),(.08,.32),(.10,.12),(.001,.02)],g0)
                cube("paper_scroll",(cx-.55,cy,z+.92),(.26,.17,.025),g0)
                for dx in (-.13,.13):
                    roll=cylinder("paper_scroll_roll",(cx-.55+dx,cy,z+.94),.035,.19,g0,16);roll.rotation_euler.x=math.pi/2
                cube("wood_painting_frame",(cx,y+.12,z+2.3),(1.2,.09,.85),g0)
                cube("painting_canvas",(cx,y+.18,z+2.3),(1.08,.025,.73),g0)
                clock=cylinder("wood_clock_case",(cx+1.5,y+.14,z+2.4),.23,.10,g0,32);clock.rotation_euler.x=math.pi/2
                face=cylinder("paper_clock_face",(cx+1.5,y+.20,z+2.4),.20,.02,g0,32);face.rotation_euler.x=math.pi/2
                for k in range(12):
                    a=k*math.tau/12;cube("metal_clock_mark",(cx+1.5+.17*math.sin(a),y+.22,z+2.4+.17*math.cos(a)),(.018,.012,.025),g0)
                cube("metal_clock_hand",(cx+1.5,y+.23,z+2.47),(.018,.012,.14),g0)

            elif role=="chapel":
                cube("stone_altar",(cx,y+d-2,z+.55),(2.4,1,1.1),g0)
                for j in range(3):
                    yy=y+2+j*2
                    cube("wood_pew_seat",(cx,yy,z+.5),(3,.55,.14),g0)
                    for dx in (-1.3,1.3):cube("wood_pew_leg",(cx+dx,yy,z+.22),(.18,.55,.44),g0)
            elif role=="dungeon":
                for j in range(13):cylinder("metal_cell_bar",(x+w-2,y+1+j*.45,z+1.35),.045,2.7,g0)
                for zz in (.15,1.35,2.55):cube("metal_cell_crossbar",(x+w-2,y+3.7,z+zz),(.12,5.5,.1),g0)
                for yy in (y+1,y+6.4):
                    for j in range(5):cylinder("metal_cell_side_bar",(x+w-2+j*.4,yy,z+1.35),.045,2.7,g0)
                cube("wood_prison_bench",(x+w-1, y+3,z+.3),(.5,2,.6),g0)
            elif role=="armory":
                for j in range(5):
                    yy=y+2+j*1.6
                    cube("wood_weapon_rack",(x+w-1,yy,z+.9),(.4,.8,1.8),g0)
                    beam("metal_spear",(x+w-1,yy,z+.2),(x+w-1,yy,z+2.2),.07,g0)
            elif role=="guest":
                cube("wood_guest_bed",(x+w-2,y+d-3,z+.3),(1.5,2.5,.6),g0)
                cube("fabric_guest_mattress",(x+w-2,y+d-3,z+.67),(1.4,2.4,.14),g0)
                table(x+2,y+2,z,1.4,.8,g0)
            else:
                table(x+w-2,y+3,z,2.5,1.1,g0)
                shelf(x+w-1.2,y+d-2,z,g0)
                if role=="laboratory":
                    for j in range(4):cylinder("metal_alchemy_vessel",(x+w-2.8+j*.45,y+3,z+1.08),.13,.4,g0)
                if role=="dressing":cube("wood_wardrobe",(x+w-1,y+5,z+1.15),(.8,1.8,2.3),g0)
        elif role=="council":
            table(x+w/2,y+d/2,z,10,2.5,g0)
            for j in range(8):
                for side in (-1,1):
                    cx=x+w/2-4.5+j*1.3;cy=y+d/2+side*2
                    cube("wood_council_chair",(cx,cy,z+.45),(.65,.65,.15),g0)
                    cube("wood_chair_back",(cx,cy+side*.3,z+.9),(.65,.12,.9),g0)
        # Role-specific furniture variants, included in the placement pass.
        if role in ("royal","guest","office","study","library"):
            cx=x+2;yy=y+d-2
            cube("wood_armchair_seat",(cx,yy,z+.48),(.8,.8,.16),g0)
            cube("fabric_armchair_cushion",(cx,yy,z+.59),(.72,.72,.12),g0)
            cube("wood_armchair_back",(cx,yy+.35,z+.96),(.8,.12,1.12),g0)
            for dx in (-.32,.32):
                cube("wood_armchair_arm",(cx+dx,yy,z+.8),(.12,.8,.14),g0)
                for dy in (-.32,.32):cube("wood_armchair_leg",(cx+dx,yy+dy,z+.2),(.12,.12,.4),g0)
        if role in ("office","study","dressing"):
            cx=x+2;yy=y+2
            cube("wood_drawer_cabinet",(cx,yy,z+.65),(1.1,.65,1.3),g0)
            for k in range(3):
                cube("wood_drawer_front",(cx,yy-.35,z+.25+k*.4),(1.04,.08,.34),g0)
                cube("metal_drawer_handle",(cx,yy-.41,z+.25+k*.4),(.24,.08,.08),g0)
        # Connected furniture components are moved as assemblies, not individual parts.
        parts=[o for o in g0.children if o not in before and o.type=="MESH"]
        from mathutils import Vector
        def bounds(o):
            m=o.matrix_basis
            pts=[m@Vector(v) for v in o.bound_box]
            return tuple(min(p[i] for p in pts) for i in range(3))+tuple(max(p[i] for p in pts) for i in range(3))
        boxes={o:bounds(o) for o in parts}
        def touch(a,b,pad=.025):
            return all(a[i]<=b[i+3]+pad and b[i]<=a[i+3]+pad for i in range(3))
        pending=set(parts);assemblies=[]
        while pending:
            seed=min(pending,key=lambda o:o.name);pending.remove(seed);group=[seed]
            for ob in group:
                hits=sorted((p for p in pending if touch(boxes[ob],boxes[p])),key=lambda p:p.name)
                group.extend(hits);pending.difference_update(hits)
            assemblies.append(group)
        occupied=[];doorx=x+w if x<12 else x;cy=y+d/2
        reserved=(doorx-2.1,cy-1.1,doorx+2.1,cy+1.1)
        def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
        for idx,group in enumerate(assemblies):
            bb=[boxes[o] for o in group];a=(min(b[0] for b in bb),min(b[1] for b in bb),max(b[3] for b in bb),max(b[4] for b in bb))
            candidates=[(0,0)]+[(i*.5,j*.5) for i in range(-int(w*2),int(w*2)+1) for j in range(-int(d*2),int(d*2)+1)]
            candidates.sort(key=lambda p:(p[0]**2+p[1]**2,p))
            found=False
            for dx,dy in candidates:
                b=(a[0]+dx,a[1]+dy,a[2]+dx,a[3]+dy)
                if b[0]<x+.25 or b[1]<y+.25 or b[2]>x+w-.25 or b[3]>y+d-.25:continue
                if overlap(b,reserved) or any(overlap((b[0]-.18,b[1]-.18,b[2]+.18,b[3]+.18),q) for q in occupied):continue
                if any(t["from"]==z and overlap(b,(t["rect"][0]-.4,t["rect"][1]-.4,t["rect"][0]+t["rect"][2]+.4,t["rect"][1]+t["rect"][3]+.4)) for t in s["stairs"]):continue
                for o in group:
                    o.location.x+=dx;o.location.y+=dy;o["furniture_assembly"]=f"{z}_{role}_{idx}"
                occupied.append(b);found=True;break
            if not found:
                # Retry on a finer grid, preserving the complete furniture assembly.
                for dx,dy in sorted(((i*.2,j*.2) for i in range(-int(w*5),int(w*5)+1) for j in range(-int(d*5),int(d*5)+1)),key=lambda p:p[0]**2+p[1]**2):
                    b=(a[0]+dx,a[1]+dy,a[2]+dx,a[3]+dy)
                    if b[0]<x+.25 or b[1]<y+.25 or b[2]>x+w-.25 or b[3]>y+d-.25:continue
                    if overlap(b,reserved) or any(overlap(b,q) for q in occupied):continue
                    if any(t["from"]==z and overlap(b,(t["rect"][0]-.4,t["rect"][1]-.4,t["rect"][0]+t["rect"][2]+.4,t["rect"][1]+t["rect"][3]+.4)) for t in s["stairs"]):continue
                    for o in group:
                        o.location.x+=dx;o.location.y+=dy;o["furniture_assembly"]=f"{z}_{role}_{idx}"
                    occupied.append(b);found=True;break
            if not found:
                for o in group:o["placement_unresolved"]=True
        # Record assembly placement outcomes for downstream regression checks.
        marker["placement_unresolved_count"]=sum(1 for o in parts if o.get("placement_unresolved"))
        # Audit unresolved layouts rather than silently claiming clearance.
# Protect every stair opening, leaving only the arrival landing open.
for t in s["stairs"]:
    x,y,w,d=t["rect"];z=t["to"];gg=groups[z]
    segments=[((x,y),(x,y+d)),((x+w,y),(x+w,y+d)),((x,y),(x+w,y)),((x,y+d),(x+w/2-1.5,y+d)),((x+w/2+1.5,y+d),(x+w,y+d))]
    for (ax,ay),(bx,by) in segments:
        beam("stone_opening_guard",(ax,ay,z+1.1),(bx,by,z+1.1),.14,gg)
        n=max(1,math.ceil(math.hypot(bx-ax,by-ay)/.65))
        for i in range(n+1):
            u=i/n;cube("stone_opening_baluster",(ax+(bx-ax)*u,ay+(by-ay)*u,z+.55),(.13,.13,1.1),gg)
    cube("stone_stair_arrival_landing",(x+w/2,y+d-.75,z-.15),(3,1.5,.3),gg)
    for xx in (x+w/2-1.5,x+w/2+1.5):
        beam("stone_landing_guard",(xx,y+d-1.5,z+1.1),(xx,y+d,z+1.1),.14,gg)
        for yy in (y+d-1.5,y+d-.75,y+d):cube("stone_landing_post",(xx,yy,z+.55),(.14,.14,1.1),gg)

# Decorative floor borders and entrance gate.
for xx in (20.8,27.2):
    cube("stone_hall_floor_border",(xx,16,hall_z+.035),(.22,23,.035),groups[hall_z])
for side in ():
    for i in range(7):cube("metal_gate_bar",(W/2+side*2.4,.4+i*.36,2),(.12,.085,4),groups[0])
    for zz in (.3,2,3.8):cube("metal_gate_crossbar",(W/2+side*2.4,1.48,zz),(.15,2.4,.12),groups[0])
# Royal banners on the outer facade, outside balcony span x=16..24.
for xx in (36,):
    for zz in (18,):
        if zz not in groups:continue
        gg=groups[zz]
        cube("metal_royal_banner_rod",(xx,-.82,zz+3.45),(2.05,.13,.13),gg)
        verts=[(xx+u,-.86-.075*math.cos(u*math.pi*2),zz+3.36-v) for v in (0,2,4,6,8) for u in (-.85,-.425,0,.425,.85)]
        faces=[(j*5+i,j*5+i+1,(j+1)*5+i+1,(j+1)*5+i) for j in range(4) for i in range(4)]
        mesh=bpy.data.meshes.new("royal_banner");mesh.from_pydata(verts,[],faces);mesh.update()
        ob=bpy.data.objects.new("banner_royal_crest",mesh);bpy.context.collection.objects.link(ob);ob.parent=gg
        ob["royal_banner"]=True
        mod=ob.modifiers.new("Cloth thickness","SOLIDIFY");mod.thickness=.018
# Room lighting fixtures, with bounded light intensity.
def mount_lantern(wall,yy,z,gg):
    xx=wall-.34
    cube("metal_lantern_wall_plate",(wall,yy,z+2.2),(.12,.26,.46),gg)
    cube("metal_lantern_bracket",(wall-.19,yy,z+1.96),(.42,.12,.14),gg)
    for dz in (-.25,.25):
        cube("metal_lantern_cap",(xx,yy,z+2.2+dz),(.32,.32,.07),gg)
    for dx in (-.135,.135):
        for dy in (-.135,.135):
            cube("metal_lantern_frame",(xx+dx,yy+dy,z+2.2),(.035,.035,.48),gg)
    cylinder("metal_lantern_finial",(xx,yy,z+2.53),.055,.12,gg,16)
    glass=cube("lantern_warm_diffuser",(xx,yy,z+2.2),(.22,.22,.42),gg)
    mat=bpy.data.materials.get("lantern_warm_diffuser")
    if mat is None:
        mat=bpy.data.materials.new("lantern_warm_diffuser");mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(.85,.48,.16,1)
        bs.inputs["Emission Color"].default_value=(1,.48,.12,1)
        bs.inputs["Emission Strength"].default_value=.35
    glass.data.materials.append(mat)
    lamp=bpy.data.lights.new("castle_lantern","POINT");lamp.energy=12;lamp.color=(1,.68,.38);lamp.shadow_soft_size=.45
    ob=bpy.data.objects.new("castle_lantern",lamp);bpy.context.collection.objects.link(ob);ob.location=(xx-.22,yy,z+2.2);ob.parent=gg

for f in s["floors"]:
    z=f["z"]
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"]
        for yy in (y+2,y+d-2):
            if abs(yy-(y+d/2))<=.95:continue
            mount_lantern(x+w-.1,yy,z,groups[z])
# Mount hall fixtures on the actual inner-facing surface of the right columns.
for yy in (7,13,19,25):
    mount_lantern(35.5-.45,yy,hall_z,groups[hall_z])
# Continuous roof perimeter guards, independently destructible bays.
for a,b in [((3.8,.5),(W-3.8,.5)),((W-.5,3.8),(W-.5,D-3.8)),((W-3.8,D-.5),(3.8,D-.5)),((.5,D-3.8),(.5,3.8))]:
    length=math.dist(a,b);n=math.ceil(length/1.2)
    for i in range(n):
        u=i/n;v=(i+1)/n
        ax,ay=[a[k]+(b[k]-a[k])*u for k in range(2)]
        bx,by=[a[k]+(b[k]-a[k])*v for k in range(2)]
        ob=beam("metal_roof_guard",(ax,ay,roof_z+1.1),(bx,by,roof_z+1.1),.12,roof)
        ob["guard_section"]=ob.name
        for j in range(4):
            t=(j+.5)/4
            post=cube("metal_roof_guard_post",(ax+(bx-ax)*t,ay+(by-ay)*t,roof_z+.55),(.09,.09,1.1),roof)
            post["guard_section"]=ob.name
# Additional authored details: door lintels, window surrounds and seating legs.
for f in s["floors"]:
    z=f["z"]
    if z==roof_z:continue
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"]
        xx=x+w if x<12 else x
        cube("stone_door_lintel",(xx,y+d/2,z+2.5),(.3,1.6,.3),groups[z])
        if f["height"]>2.65:cube("stone_door_upper_wall",(xx,y+d/2,z+(f["height"]+2.65)/2),(.2,1.6,f["height"]-2.65),groups[z])
        pivot=bpy.data.objects.new("room_door_hinge",None);bpy.context.collection.objects.link(pivot);pivot.parent=groups[z];pivot.location=(xx,y+d/2-.72,z);pivot["interactive_door"]=True;pivot["hinge_pivot"]=True;pivot["door_sign"]=1 if x<12 else -1
        door=cube("wood_room_door",(0,.72,1.15),(.12,1.44,2.3),pivot)
        pivot["room_role"]=room["id"]
        door["room_role"]=room["id"]
        door["door_axis"]="z"
        for yy in (y+d/2-.8,y+d/2+.8):cube("stone_door_jamb",(xx,yy,z+1.2),(.3,.16,2.4),groups[z])
    for x in (.25,W-.25):
        for y in range(5,int(D)-3,5):
            for yy in (y-.75,y+.75):cube("stone_window_jamb",(x,yy,z+2.05),(.65,.15,1.9),groups[z])
            cube("stone_window_ledge",(x,y,z+1.08),(.8,1.6,.16),groups[z])
for j in range(8):
    for side in (-1,1):
        cx=24-4.5+j*1.3;cy=10+side*2
        for dx in (-.24,.24):
            for dy in (-.24,.24):cube("wood_chair_leg",(cx+dx,cy+dy,10.2),(.08,.08,.4),groups[10])
# Split long horizontal guards into independently destructible physical bays.
from mathutils import Vector
for rail in list(bpy.context.scene.objects):
    if rail.type!="MESH" or not any(k in rail.name for k in ("opening_guard","atrium_rail","stair_handrail")):continue
    length=max(v.co.z for v in rail.data.vertices)-min(v.co.z for v in rail.data.vertices) if rail.rotation_mode=="QUATERNION" else max(rail.dimensions)
    if length<1.5:continue
    axis=rail.rotation_quaternion@Vector((0,0,1)) if rail.rotation_mode=="QUATERNION" else Vector((1,0,0))
    center=rail.location.copy();parent=rail.parent;name=rail.name
    count=math.ceil(length/1.2)
    for i in range(count):
        a=center+axis*(length*(i/count-.5));b=center+axis*(length*((i+1)/count-.5))
        part=beam(name+"_bay",a,b,.15,parent)
        part["guard_section"]=part.name
        mid=(a+b)/2
        post=cube("stone_guard_bay_post",(mid.x,mid.y,mid.z-.5),(.14,.14,1),parent)
        post["guard_section"]=part.name
    bpy.data.objects.remove(rail,do_unlink=True)
# Add stone plinths and decorative bands outside circulation zones.
for x in (.25,W-.25):
    for z in [f["z"] for f in s["floors"] if f["z"]>0]:
        cube("stone_facade_stringcourse",(x,D/2,z),(.75,D,.22),groups[z])
for y in (7,13,19,25):
    for x in (12.5,35.5):
        cylinder("stone_column_plinth",(x,y,hall_z+.12),.82,.24,groups[hall_z],16)
from shared_geometry import sculpt_ellipsoid, curved_petal, finish_architecture
def lion_statue(x,y,g):
    group=f"lion_{x}_{y}"
    cylinder("stone_lion_plinth",(x,y,.35),.78,.7,g)
    for name,dx,dy,z,sx,sy,sz in [
        ("body",0,.12,1.15,.39,.66,.45),("chest",0,-.28,1.43,.37,.35,.57),
        ("mane",0,-.36,1.88,.48,.39,.52),("head",0,-.56,1.98,.30,.31,.32),
        ("muzzle",0,-.82,1.87,.22,.19,.14),("nose",0,-.96,1.94,.12,.07,.07)]:
        sculpt_ellipsoid("stone_lion_"+name,(x+dx,y+dy,z),(sx,sy,sz),g,group)
    for side in (-1,1):
        for name,dx,dy,z,sx,sy,sz in [("ear",.23,-.5,2.22,.12,.09,.13),("eye",.14,-.79,2.04,.045,.035,.04),("foreleg",.22,-.35,1.03,.13,.15,.38),("paw",.22,-.52,.78,.16,.25,.10),("haunch",.28,.43,1.03,.22,.32,.29)]:
            sculpt_ellipsoid("stone_lion_"+name,(x+side*dx,y+dy,z),(sx,sy,sz),g,group)
    for i in range(12):
        a=i*math.tau/12
        sculpt_ellipsoid("stone_lion_mane_lock",(x+.37*math.cos(a),y-.32,1.88+.42*math.sin(a)),(.13,.22,.18),g,group)
    for side in (-1,1):
        sculpt_ellipsoid("stone_lion_brow",(x+side*.14,y-.79,2.095),(.10,.055,.045),g,group)
        sculpt_ellipsoid("stone_lion_cheek",(x+side*.12,y-.81,1.87),(.13,.12,.10),g,group)
        for j in range(3):
            sculpt_ellipsoid("stone_lion_toe",(x+side*.22+(j-1)*.075,y-.70,.78),(.048,.09,.055),g,group)
    for side in (-1,1):
        sculpt_ellipsoid("stone_lion_lower_jaw",(x+side*.08,y-.80,1.78),(.12,.14,.075),g,group)
        for j in range(5):
            sculpt_ellipsoid("stone_lion_mane_ridge",(x+side*(.31+.025*j),y-.25+.035*j,2.13-.12*j),(.09,.15,.16),g,group)
    for j in range(5):
        a=j*.42
        sculpt_ellipsoid("stone_lion_tail",(x+.28+.20*math.sin(a),y+.60-.12*j,1.03-.045*j),(.075,.11,.075),g,group)
    sculpt_ellipsoid("stone_lion_tail_tuft",(x+.46,y+.08,.83),(.12,.14,.11),g,group)
    # Keep the original sculpture parts until the optional remesh succeeds.
    parts=[o for o in g.children if o.type=="MESH" and o.get("damage_group")==group]
    copies=[]
    try:
        for original in parts:
            ob=original.copy();ob.data=original.data.copy()
            bpy.context.collection.objects.link(ob);copies.append(ob)
        if copies:
            bpy.ops.object.select_all(action="DESELECT")
            for ob in copies:ob.select_set(True)
            bpy.context.view_layer.objects.active=copies[0]
            bpy.ops.object.join()
            ob=bpy.context.object;copies=[ob]
            bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
            rem=ob.modifiers.new("Continuous carved stone","REMESH");rem.mode="VOXEL";rem.voxel_size=.022
            bpy.ops.object.modifier_apply(modifier=rem.name)
            smooth=ob.modifiers.new("Stone surface finish","SMOOTH");smooth.factor=.65;smooth.iterations=3
            bpy.ops.object.modifier_apply(modifier=smooth.name)
            dec=ob.modifiers.new("Mobile sculpture budget","DECIMATE");dec.ratio=.55
            bpy.ops.object.modifier_apply(modifier=dec.name)
            if len(ob.data.polygons)<100:raise RuntimeError("Invalid sculpture remesh")
            ob.name="stone_lion_sculpture";ob["damage_group"]=group
            for p in ob.data.polygons:p.use_smooth=True
            for original in parts:bpy.data.objects.remove(original,do_unlink=True)
    except Exception as exc:
        print("SCULPTURE_FALLBACK:",repr(exc),flush=True)
        for ob in copies:
            try:bpy.data.objects.remove(ob,do_unlink=True)
            except ReferenceError:pass
# Entrance garden and carved facade details.
for xx in (8,16,32,40):
    cube("stone_garden_planter",(xx,-4,.3),(3,2,.6),groups[0])
    cube("grass_garden_bed",(xx,-4,.62),(2.7,1.7,.12),groups[0])
    lion_statue(xx,-7,groups[0])
cube("stone_garden_walk",(24,-5,-.12),(6,10,.24),groups[0])
for xx in (20.8,27.2):
    cylinder("stone_gate_column",(xx,-.45,2.4),.48,4.8,groups[0])
    cylinder("stone_gate_capital",(xx,-.45,4.7),.7,.35,groups[0])
# Associate guard rails and posts into local destruction bays.
for ob in list(bpy.context.scene.objects):
    if ob.type=="MESH" and any(k in ob.name for k in ("stone_baluster","stone_atrium_baluster","stone_opening_baluster")):
        ob["guard_supported"]=True
guards=[o for o in bpy.context.scene.objects if o.type=="MESH" and any(k in o.name for k in ("guard","baluster","handrail","atrium_rail"))]
for o in guards:
    if o.get("guard_section"):continue
    p=o.location
    o["guard_section"]="guard_%s_%d_%d_%d"%(o.parent.name if o.parent else "root",round(p.x/1.2),round(p.y/1.2),round(p.z/1.5))
    o["break_removes_collision"]=True
# Dedicated hardware and edge details for functional fixtures.
for ob in list(bpy.context.scene.objects):
    if ob.type!="MESH":continue
    p=ob.location;g=ob.parent
    if ob.name.startswith("wood_storage_chest"):
        for dx in (-.48,.48):
            cube("metal_chest_strap",(p.x+dx,p.y,p.z+.405),(.09,.85,.025),g)
    elif ob.name.startswith("wood_wardrobe"):
        for dy in (-.13,.13):cylinder("metal_wardrobe_knob",(p.x-.43,p.y+dy,p.z),.055,.09,g)
    elif ob.name.startswith("wood_room_door"):
        # Keep door hardware in the moving mesh hierarchy.
        knob=cylinder("metal_door_knob",(p.x-.09,p.y+.52,p.z+.05),.055,.12,g)
        knob.parent=ob;knob.location-=p
        knob["dynamicCollision"]=True
# Hinged entrance gates, iron cell doors, room furnishings and lift.
for side in (-1,1):
    pivot=bpy.data.objects.new("castle_gate_leaf",None);bpy.context.collection.objects.link(pivot);pivot.parent=groups[0];pivot.location=(W/2+side*2.45,.25,0);pivot["interactive_door"]=True;pivot["hinge_pivot"]=True;pivot["door_sign"]=side
    for i in range(9):cube("metal_gate_bar",(-side*(.12+i*.27),0,2),(.09,.13,4),pivot)["damage_group"]=f"entrance_gate_{side}"
    for zz in (.2,1.8,3.8):cube("metal_gate_crossbar",(-side*1.2,0,zz),(2.4,.16,.12),pivot)["damage_group"]=f"entrance_gate_{side}"
for f in s["floors"]:
    z=f["z"];gg=groups[z]
    for room in f["rooms"]:
        x,y,w,d=room["rect"];role=room["id"]
        if role in ("office","study","library","royal"):
            cx=x+w/2;cy=y+d-.45
            cube("wood_clock_case",(cx,cy,z+1.25),(.65,.45,2.5),gg)
            face=cylinder("metal_clock_face",(cx,cy-.25,z+2.08),.27,.05,gg);face.rotation_euler.x=math.pi/2
            cube("metal_clock_hand",(cx,cy-.29,z+2.17),(.035,.035,.18),gg)
            cube("metal_clock_pendulum",(cx,cy-.25,z+.95),(.045,.04,.65),gg)
        if role=="kitchen":
            cube("stone_kitchen_sink",(x+1,y+d-1,z+.85),(1.3,.8,.2),gg)
            cube("wood_sink_stand",(x+1,y+d-1,z+.35),(1.2,.7,.7),gg)
        if role=="dungeon":
            pivot=bpy.data.objects.new("iron_cell_door",None);bpy.context.collection.objects.link(pivot);pivot.parent=gg;pivot.location=(x+w-2,y+1,z);pivot["interactive_door"]=True;pivot["hinge_pivot"]=True
            for j in range(5):cube("metal_cell_door_bar",(0,j*.27,1.35),(.09,.09,2.7),pivot)
            for zz in (.15,2.55):cube("metal_cell_door_frame",(0,.55,zz),(.12,1.2,.12),pivot)
            for ob in list(gg.children):
                if ob.name.startswith("metal_cell_bar") and abs(ob.location.x-(x+w-2))<.1 and y+.9<=ob.location.y<y+2.25:bpy.data.objects.remove(ob,do_unlink=True)
# Continuous, player-width stone approaches connect the forecourt, main entrance and rear garden.
# Keep a 6 m clear central lane; raised borders remain outside the navigation envelope.
for yy in range(-15,1):
    cube("stone_front_approach_paver",(24,yy+.5,.055),(6,.94,.11),groups[0])
for xx in (20.75,27.25):
    cube("stone_front_approach_border",(xx,-7.5,.09),(.18,15,.18),groups[0])
# Rear courtyard access crosses the reserved rear opening and reaches the garden court.
for yy in range(original_D,original_D+13):
    cube("stone_rear_courtyard_walkway",(24,yy+.5,.055),(4,.94,.11),groups[0])
for xx in (21.85,26.15):
    cube("stone_rear_walkway_edge",(xx,original_D+6,.09),(.14,12,.18),groups[0])
# Open-air entrance courtyard, outside the main circulation axis.
for xx in (10,38):
    cube("stone_courtyard_paving",(xx,-11,-.12),(10,7,.24),groups[0])
    cylinder("stone_fountain_base",(xx,-11,.25),1.7,.5,groups[0])
    cylinder("stone_fountain_column",(xx,-11,.9),.35,1.3,groups[0])
    cylinder("stone_fountain_bowl",(xx,-11,1.55),.8,.18,groups[0])
# Walkable front balconies with hinged doors and supported balustrades.
for z in (5,14,22):
    gg=groups[z]
    cube("stone_balcony_floor",(20,-2,z-.2),(8,4,.4),gg)
    for xx in (16.1,23.9):
        cube("stone_balcony_guard",(xx,-2,z+.55),(.2,4,1.1),gg)
        beam("stone_balcony_bracket",(xx,.1,z-2),(xx,-3.5,z-.3),.45,gg)
    for i in range(17):
        cube("stone_baluster",(16+i*.5,-3.9,z+.5),(.18,.18,1),gg)
    cube("stone_balcony_handrail",(20,-3.9,z+1.05),(8,.25,.2),gg)
    door=bpy.data.objects.new("balcony_door_hinge",None);bpy.context.collection.objects.link(door);door.parent=gg;door.location=(19,.25,z);door["interactive_door"]=True;door["hinge_pivot"]=True;door["door_sign"]=1
    cube("wood_balcony_door",(1,0,1.2),(1.94,.14,2.4),door)
from garden_geometry import garden_factory
garden_tile, garden_surface, garden_fountain = garden_factory(cube, cylinder, small_lathe)
# Expanded rear garden court, 18 x 12 m, with unobstructed central paths.
gg=groups[0]
cy=original_D+6
garden_surface("stone_courtyard_paving",24,cy,.05,18,12,gg)
for xx in (18.5,29.5):
    for yy in (cy-3,cy+3):
        garden_surface("grass_courtyard_lawn",xx,yy,.125,5,4,gg)
        cube("soil_flowerbed",(xx,yy,.18),(2,1.2,.18),gg)
        for i in range(12):
            x=xx+(i%6-2.5)*.3;y=yy+(i//6-.5)*.45
            group=f"flower_{x}_{y}"
            cylinder("foliage_flower_stem",(x,y,.4),.018,.35,gg,8)["damage_group"]=group
            for j in range(7):
                a=j*math.tau/7
                curved_petal(("flower_red" if i%2 else "flower_gold")+"_petal",x,y,.6,a,gg,group)
            sculpt_ellipsoid("flower_gold_center",(x,y,.62),(.045,.045,.025),gg,group)
            for side in (-1,1):
                leaf=sculpt_ellipsoid("foliage_flower_leaf",(x+side*.065,y,.42+side*.035),(.095,.033,.015),gg,group)
                if leaf is not None:leaf.rotation_euler.y=side*.35
        cube("wood_garden_bench",(xx,yy+1.5,.5),(2,.48,.12),gg)
        for dx in (-.75,.75):
            cube("wood_bench_back_post",(xx+dx,yy+1.72,.78),(.09,.09,.65),gg)
        for zz in (.79,.96):
            cube("wood_bench_back_slats",(xx,yy+1.72,zz),(1.85,.08,.12),gg)

        for dx in (-.7,.7):cube("stone_bench_leg",(xx+dx,yy+1.5,.25),(.2,.4,.5),gg)
        tx=xx;ty=yy-1.4
        group=f"tree_{tx}_{ty}"
        small_lathe("wood_tree_trunk",(tx,ty,0),[(.24,0),(.19,.18),(.145,.65),(.12,1.25),(.075,1.85),(.035,2.15)],gg,20)["damage_group"]=group
        for j in range(5):
            a=j*math.tau/5
            beam("wood_tree_root",(tx,ty,.22),(tx+.38*math.cos(a),ty+.38*math.sin(a),.08),.095,gg)["damage_group"]=group
        for i in range(9):
            a=i*2.399;dx=.58*math.cos(a);dy=.58*math.sin(a);h=2.1+.22*(i%4)
            beam("wood_tree_branch",(tx,ty,1.3),(tx+dx,ty+dy,h),.065,gg)["damage_group"]=group
            for k in (-1,1):
                beam("wood_tree_twig",(tx+dx*.65,ty+dy*.65,h-.25),(tx+dx+k*.20,ty+dy-k*.15,h+.18),.028,gg)["damage_group"]=group
            for j in range(7):
                b=j*2.399
                sculpt_ellipsoid("foliage_courtyard_leaf_cluster",(tx+dx+.27*math.cos(b),ty+dy+.27*math.sin(b),h+.15*(j%3)),(.25+.035*(j%3),.19+.025*(j%2),.28),gg,group)
garden_fountain(24,cy,.05,gg)
for xx in (16.5,31.5):
    lion_statue(xx,cy,gg)
for z in groups:
    if z<=0:continue
    for xx in (15,33):cube("stone_courtyard_guard",(xx,cy,z+.55),(.16,12,1.1),groups[z])
    for yy in (original_D,original_D+12):cube("stone_courtyard_guard",(24,yy,z+.55),(18,.16,1.1),groups[z])
# Roof garden: reserve stair arrivals, roof voids and lift shaft.
roof_reserved=[t["rect"] for t in s["stairs"] if t["to"]==roof_z]+s["floors"][-1].get("voids",[])+[[15,original_D,18,12],[W-9.2,original_D+4.8,2.4,2.4]]
def roof_clear(x,y,w,d):
    return x-w/2>4 and x+w/2<W-4 and y-d/2>4 and y+d/2<original_D-2 and not any(x+w/2+1>a and x-w/2-1<a+b and y+d/2+1>c and y-d/2-1<c+e for a,c,b,e in roof_reserved)
for xx in (W*.25,W*.75):
    for yy in (original_D*.25,original_D*.65):
        if not roof_clear(xx,yy,5,4):continue
        garden_surface("grass_roof_garden_lawn",xx,yy,roof_z+.13,5,4,roof)
        for dx in (-2.4,2.4):cube("stone_roof_planter_edge",(xx+dx,yy,roof_z+.22),(.18,4,.35),roof)
        for dy in (-1.9,1.9):cube("stone_roof_planter_edge",(xx,yy+dy,roof_z+.22),(5,.18,.35),roof)
        for i in range(10):
            x=xx+(i%5-2)*.7;y=yy+(i//5-.5)*1.3
            group=f"roof_flower_{x}_{y}"
            cylinder("foliage_roof_flower_stem",(x,y,roof_z+.3),.025,.35,roof,8)["damage_group"]=group
            for j in range(7):
                a=j*math.tau/7
                curved_petal(("flower_red" if i%2 else "flower_gold")+"_roof_petal",x,y,roof_z+.52,a,roof,group)
            sculpt_ellipsoid("flower_gold_roof_center",(x,y,roof_z+.54),(.045,.045,.025),roof,group)
        cube("wood_roof_garden_bench",(xx,yy-1.3,roof_z+.55),(2,.48,.12),roof)
        for dx in (-.7,.7):cube("stone_roof_bench_leg",(xx+dx,yy-1.3,roof_z+.32),(.2,.4,.5),roof)
for xx,yy in ((W/2,original_D*.4),(W/2,original_D*.75),(W*.25,original_D*.5)):
    if not roof_clear(xx,yy,4,4):continue
    cylinder("stone_roof_fountain_base",(xx,yy,roof_z+.25),1.5,.5,roof)
    cylinder("water_roof_fountain_surface",(xx,yy,roof_z+.52),1.3,.035,roof)
    cylinder("stone_roof_fountain_column",(xx,yy,roof_z+.95),.25,.85,roof)
    cylinder("stone_roof_fountain_bowl",(xx,yy,roof_z+1.4),.65,.15,roof)
    cylinder("water_roof_fountain_surface",(xx,yy,roof_z+1.49),.55,.025,roof)
    break
# Rope lift visual assembly; platform stops are defined in exported metadata.
lift=bpy.data.objects.new("medieval_lift",None);bpy.context.collection.objects.link(lift);lift.parent=groups[-8];lift.location=(W-8,original_D+6,-8);lift["lift_platform"]=True;lift["lift_stops"]=json.dumps([f["z"] for f in s["floors"]])
cube("wood_lift_platform",(0,0,.1),(2,2,.2),lift)
for dx in (-.9,.9):
    for dy in (-.9,.9):cube("wood_lift_post",(dx,dy,1.1),(.12,.12,2),lift)
    beam("metal_lift_rope",(W-8+dx,original_D+6,-6),(W-8+dx,original_D+6,roof_z+1),.045,groups[0])
# Guard the lift shaft on three sides, leaving the north approach open.
for f in s["floors"]:
    z=f["z"]
    for xx in (W-9.2,W-6.8):
        cube("metal_lift_shaft_guard",(xx,original_D+6,z+.55),(.1,2.4,1.1),groups[z])
    cube("metal_lift_shaft_guard",(W-8,original_D+4.8,z+.55),(2.4,.1,1.1),groups[z])
# Landing safety gates, opened only when the platform is present.
for f in s["floors"]:
    z=f["z"];gg=groups[z]
    gate=cube("metal_lift_safety_gate",(W-8,original_D+7.2,z+.65),(2.4,.12,1.3),gg)
    gate["lift_safety_gate"]=True;gate["lift_stop"]=z
# Dedicated lift alcove, with open north landing.
for f in s["floors"]:
    z=f["z"];h=f["height"]
    for xx in (W-10.1,W-5.9):
        cube("stone_lift_room_wall",(xx,original_D+6,z+h/2),(.25,3.8,h),groups[z])
    cube("stone_lift_room_wall",(W-8,original_D+4.1,z+h/2),(4.2,.25,h),groups[z])
# Continuous balcony edge protection and visible architectural ornament.
for z in (5,14,22):
    cube("stone_balcony_guard_lower",(20,-3.9,z+.22),(8,.18,.44),groups[z])
for xx in (8,16,32,40):
    pass
    for dx in (-.8,0,.8):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.38,location=(xx+dx,-4,.95))
        ob=bpy.context.object;ob.name="foliage_garden_shrub";ob.parent=groups[0]
for z in (5,10,14,18,22):
    for xx in (6,12,30,36,42):
        cube("stone_facade_relief",(xx,-.48,z+.55),(.75,.24,.85),groups[z])
        cube("metal_facade_crest",(xx,-.63,z+.55),(.36,.08,.36),groups[z])
# Layered facade reliefs on existing decorative panels, clear of entrances.
for z in (5,10,14,18,22):
    for xx in (6,12,30,36,42):
        for dx in (-.39,.39):
            cube("stone_facade_panel_border",(xx+dx,-.60,z+.55),(.065,.10,.94),groups[z])
        for dz in (.10,1.0):
            cube("stone_facade_panel_border",(xx,-.60,z+dz),(.84,.10,.065),groups[z])
        for j in range(4):
            a=j*math.tau/4
            ob=sculpt_ellipsoid("metal_facade_crest_petal",(xx+.13*math.cos(a),-.70,z+.55+.13*math.sin(a)),(.075,.035,.075),groups[z],f"facade_crest_{xx}_{z}")
        sculpt_ellipsoid("metal_facade_crest_boss",(xx,-.73,z+.55),(.065,.035,.065),groups[z],f"facade_crest_{xx}_{z}")
# Balcony cornices follow existing front edges without reducing walking space.
for z in (5,14,22):
    for dz,depth in ((-.12,.22),(-.23,.16)):
        cube("stone_facade_balcony_cornice",(20,-4.02,z+dz),(8.15,depth,.10),groups[z])
# Reusable architectural finish pass, preserving structural dimensions.
finish_architecture(list(bpy.context.scene.objects))
# Carved column collars and plinth mouldings in the royal hall.
for yy in (7,13,19,25):
    for xx in (12.5,35.5):
        small_lathe("stone_column_carved_base",(xx,yy,hall_z),[(.78,0),(.78,.09),(.65,.13),(.60,.23),(.48,.32)],groups[hall_z],32)
        small_lathe("stone_column_carved_capital",(xx,yy,hall_z+4.05),[(.48,0),(.55,.08),(.72,.16),(.76,.25),(.76,.32)],groups[hall_z],32)
# Royal architectural ornament, kept outside the central circulation route.
for yy in (7,13,19,25):
    for xx in (12.5,35.5):
        for dz in (.38,3.75):
            small_lathe("metal_column_gilt_band",(xx,yy,hall_z+dz),[(.51,0),(.55,.025),(.55,.075),(.51,.10)],groups[hall_z],32)
        for j in range(12):
            a=j*math.tau/12
            cube("stone_column_fluting",(xx+.43*math.cos(a),yy+.43*math.sin(a),hall_z+2.05),(.075,.075,3.05),groups[hall_z])
for side in (-1,1):
    for j in range(5):
        zz=hall_z+1.45+j*.22
        sculpt_ellipsoid("metal_throne_carved_rosette",(24+side*.62,27.28,zz),(.09,.045,.09),groups[hall_z],"royal_throne")
# Furniture finishing: bevel exposed edges, add carved seat and throne details.
from shared_geometry import finish_furniture
finish_furniture(list(bpy.context.scene.objects))
for side in (-1,1):
    cylinder("metal_throne_arm_finial",(24+side*.7,26.45,hall_z+1.45),.13,.22,groups[hall_z])
    cube("metal_throne_back_trim",(24+side*.65,27.35,hall_z+1.85),(.08,.08,1.8),groups[hall_z])
cube("fabric_throne_cushion",(24,27,hall_z+1.17),(1.24,1.05,.12),groups[hall_z])
# Royal seat upholstery and carved back panel, attached to the throne.
for side in (-1,1):
    for j in range(5):
        sculpt_ellipsoid("metal_throne_upholstery_stud",(24+side*.54,27.345,hall_z+1.42+j*.25),(.035,.025,.035),groups[hall_z],"royal_throne")
    small_lathe("wood_throne_arm_support",(24+side*.7,26.55,hall_z+1.08),[(.10,0),(.10,.05),(.065,.12),(.09,.22),(.10,.25)],groups[hall_z],16)
back=cube("fabric_throne_back_pad",(24,27.34,hall_z+1.91),(1.04,.12,1.40),groups[hall_z])
back["damage_group"]="royal_throne"
mod=back.modifiers.new("Rounded upholstery","BEVEL");mod.width=.055;mod.segments=3
for row in range(4):
    for col in range(3):
        sculpt_ellipsoid("metal_throne_tuft_button",(24+(col-1)*.27,27.265,hall_z+1.48+row*.28),(.028,.018,.028),groups[hall_z],"royal_throne")
for ob in bpy.context.scene.objects:
    if ob.type=="MESH" and ob.name.startswith(("wood_throne","metal_throne","fabric_throne")):
        ob["damage_group"]="royal_throne"
# Architectural detailing confined to exterior wall faces, preserving navigation.
for f in s["floors"]:
    z,h=f["z"],f["height"]
    if z<0 or z==roof_z:continue
    g=groups[z]
    for x in (6,12,30,36,42):
        for dz,depth in ((h-.12,.18),(h-.29,.12)):
            cube("stone_facade_carved_cornice",(x,-.46,z+dz),(2.4,depth,.12),g)
        for dx in (-.46,.46):
            cube("stone_facade_panel_border",(x+dx,-.48,z+1.0),(.08,.12,.72),g)
    for x in (-.10,W+.10):
        for y in range(5,int(D)-3,5):
            cube("stone_window_carved_sill",(x,y,z+1.05),(.30,1.65,.12),g)
            cube("stone_window_carved_lintel",(x,y,z+3.05),(.30,1.65,.14),g)
# Physically plausible fixture falloff and warm/cool contrast.
for lamp in bpy.data.lights:
    if lamp.type=="POINT":
        lamp.energy=max(lamp.energy,32)
        lamp.shadow_soft_size=.30
# Small leaf clusters on existing crowns, without new ground obstacles.
for ob in list(bpy.context.scene.objects):
    if ob.name.startswith("foliage_courtyard_leaf_cluster") and sum(ord(c) for c in ob.name)%5==0:
        ob.scale.x*=1.12
        ob.scale.y*=.86
        ob.rotation_euler.z=(sum(ord(c) for c in ob.name)%31)*.19
# Shared architectural finishing for exposed decorative edges.
for ob in list(bpy.context.scene.objects):
    if ob.type!="MESH" or not ob.name.startswith(("stone_facade_panel","stone_window_carved","stone_facade_carved","metal_facade_crest","wood_throne","stone_column_carved")):continue
    if any(m.type=="BEVEL" for m in ob.modifiers):continue
    bevel=ob.modifiers.new("Architectural edge highlights","BEVEL")
    bevel.width=.025;bevel.segments=3;bevel.use_clamp_overlap=True
    normal=ob.modifiers.new("Weighted architectural normals","WEIGHTED_NORMAL")
    normal.keep_sharp=True
# Finish furniture silhouettes using dimension-limited bevels.
bpy.context.view_layer.update()
for ob in list(bpy.context.scene.objects):
    if ob.type!="MESH" or not ob.name.startswith(("wood_bookcase","wood_desk","wood_table","wood_bench","wood_chest","wood_cabinet","fabric_throne")):continue
    if any(m.type=="BEVEL" for m in ob.modifiers):continue
    width=min(.035,min(ob.dimensions)*.12)
    if width<.002:continue
    mod=ob.modifiers.new("Furniture edge finish","BEVEL")
    mod.width=width;mod.segments=3;mod.use_clamp_overlap=True
    mod=ob.modifiers.new("Furniture weighted normals","WEIGHTED_NORMAL")
    mod.keep_sharp=True
# Authored procedural surface design, shared by material family.
surface_specs={
    "wood":((.19,.075,.025,1),(.48,.25,.10,1),.65,0,5, .08),
    "stone":((.24,.23,.21,1),(.65,.62,.55,1),.86,0,18,.045),
    "metal":((.12,.08,.035,1),(.55,.32,.12,1),.38,.8,35,.012),
    "fabric":((.12,.018,.025,1),(.42,.07,.09,1),.85,0,95,.018),
}
for family,(dark,light,rough,metallic,scale,bump) in surface_specs.items():
    mat=bpy.data.materials.new("castle_surface_"+family);mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metallic
    coord=nodes.new("ShaderNodeTexCoord");noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=scale
    mapping=nodes.new("ShaderNodeVectorMath");mapping.operation="MULTIPLY";mapping.inputs[1].default_value=(8,8,.5) if family=="wood" else (1,1,1)
    links.new(coord.outputs["Object"],mapping.inputs[0]);links.new(mapping.outputs["Vector"],noise.inputs["Vector"])
    ramp=nodes.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=dark;ramp.color_ramp.elements[1].color=light
    links.new(noise.outputs["Fac"],ramp.inputs[0]);links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    bn=nodes.new("ShaderNodeBump");bn.inputs["Strength"].default_value=.35;bn.inputs["Distance"].default_value=bump
    links.new(noise.outputs["Fac"],bn.inputs["Height"]);links.new(bn.outputs["Normal"],bs.inputs["Normal"])
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH" or not ob.name.startswith(family+"_") or ob.data.materials:continue
        ob.data.materials.append(mat)
        ob["surface_family"]=family
        ob["surface_requires_bake"]=True
# GLTF-compatible garden materials, deliberately independent of stone atlas.
garden_colors={"grass":(.09,.27,.035,1),"foliage":(.035,.19,.045,1),"soil":(.12,.065,.025,1),"flower_red":(.65,.035,.08,1),"flower_gold":(.9,.52,.035,1),"water":(.055,.34,.46,1)}
for family,color in garden_colors.items():
    mat=bpy.data.materials.new("garden_"+family);mat.use_nodes=True;mat.diffuse_color=color
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=color;bs.inputs["Roughness"].default_value=.18 if family=="water" else .88
    for ob in bpy.context.scene.objects:
        if ob.type=="MESH" and ob.name.startswith(family+"_"):
            ob.data.materials.clear();ob.data.materials.append(mat);ob["surface_family"]=family
# Explicit fallback materials for otherwise unassigned meshes.
fallback_specs={"roof":(.16,.20,.25,1),"wax":(.82,.73,.46,1),"ceramic":(.78,.75,.66,1),"glass":(.35,.55,.65,1),"food":(.48,.25,.08,1)}
fallback={}
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if not ob.data.materials:
        family=ob.name.split("_")[0]
        if family not in fallback:
            color=fallback_specs.get(family,(.42,.39,.34,1))
            mat=bpy.data.materials.new("castle_fallback_"+family);mat.use_nodes=True;mat.diffuse_color=color
            bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=color;bs.inputs["Roughness"].default_value=.75
            fallback[family]=mat
        ob.data.materials.append(fallback[family]);ob["surface_family"]=family;ob["surface_requires_bake"]=True
    if not ob.data.uv_layers:
        uv=ob.data.uv_layers.new(name="SurfaceUV")
        for poly in ob.data.polygons:
            axis=max(range(3),key=lambda i:abs(poly.normal[i]))
            axes=[i for i in range(3) if i!=axis]
            for li in poly.loop_indices:
                co=ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv=(co[axes[0]],co[axes[1]])
# Explicit material lifecycle metadata for castle meshes.
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    mat=ob.name.split("_")[0]
    ob["damageable"]=True;ob["damage_hp"]={"stone":300,"metal":250,"wood":100,"fabric":30}.get(mat,100)
    ob["combustible"]=mat in ("wood","fabric","wax")
    ob["collision_shape"]="mesh"
    if ob.get("interactive_door") or (ob.parent and ob.parent.get("interactive_door")):ob["dynamicCollision"]=True
    if any(k in ob.name for k in ("guard","baluster","handrail","atrium_rail","merlon")):
        ob["break_removes_collision"]=True;ob["fall_hazard"]=True;ob["damage_hp"]=80
        ob["guard_section"]=ob.get("guard_section",ob.name)
    ob["lifecycle_states"]="intact,aged,damaged,destroyed"+(",burning,charred" if ob["combustible"] else "")

# Assign deterministic damage groups and audit stair dimensions.
import hashlib
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if ob.name.startswith(("stone_outer_wall","stone_north_wall","stone_south_wall")):
        ob["damage_group"]=ob.name
        ob["ruin_candidate"]=int(hashlib.sha256(ob.name.encode()).hexdigest()[:8],16)%5==0
    if ob.get("guard_section"):
        ob["ruin_candidate"]=int(hashlib.sha256(str(ob["guard_section"]).encode()).hexdigest()[:8],16)%7==0
stair_audit=[]
for t in s["stairs"]:
    rise=t["to"]-t["from"];n=math.ceil(rise/.17);run=t["rect"][3]-3
    stair_audit.append({"from":t["from"],"to":t["to"],"riser":rise/n,"tread":run/n,"width":3,"landing":1.5,"dimension_pass":rise/n<=.18 and run/n>=.25})
out.mkdir(parents=True,exist_ok=True)
(out/"furniture-placement-audit.json").write_text(json.dumps({"unresolved":[o.name for o in bpy.context.scene.objects if o.get("placement_unresolved")],"assembly_count":len({o.get("furniture_assembly") for o in bpy.context.scene.objects if o.get("furniture_assembly")})},indent=2))
(out/"stair-audit.json").write_text(json.dumps(stair_audit,indent=2))
bpy.context.view_layer.update()
issues=[]
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if not all(math.isfinite(v) for v in ob.dimensions) or min(ob.dimensions)<=0:
        issues.append({"object":ob.name,"issue":"invalid dimensions"})
    if ob.get("break_removes_collision") and not ob.get("guard_section"):
        issues.append({"object":ob.name,"issue":"missing guard section"})
(out/"geometry-audit.json").write_text(json.dumps({"issues":issues,"mesh_count":sum(o.type=="MESH" for o in bpy.context.scene.objects),"guard_count":sum(bool(o.get("break_removes_collision")) for o in bpy.context.scene.objects),"navigation_validated":False},indent=2))
if issues:raise ValueError(issues)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"castle_design-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"castle_design-review.glb").resolve()),export_format="GLB",export_extras=True,export_lights=True,export_apply=True)
(out/"audit.json").write_text(json.dumps({"status":"review_only","layout_errors":errors,"limitations":["structural prototype","tower access and room navigation not validated","navigation and detailed furniture not validated"]}))
