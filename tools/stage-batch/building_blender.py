"""Layout-driven architectural blockout, not a finished textured asset."""
import bpy,json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_layout import validate
from building_parts import add_parts
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
spec=json.loads(src.read_text());validate(spec)
# Provisional multi-storey design, pending source measurement.
family=spec["family"]
if family in ("castle","manor","inn","weapon_shop","item_shop") and len(spec["floors"])==1:
    import copy
    upper=copy.deepcopy(spec["floors"][0])
    upper["level"]=1;upper["elevation"]=float(spec["floors"][0]["height"]);upper["height"]=3.2
    upper["exterior_openings"]=[];upper["interior_boundary_openings"]=[];upper["parts"]=[]
    spec["floors"].append(upper)

if family=="castle":
    import copy
    third=copy.deepcopy(spec["floors"][-1]);third["level"]=2;third["elevation"]=sum(float(x["height"]) for x in spec["floors"]);third["parts"]=[];spec["floors"].append(third)
if family=="inn":spec["footprint"]=[max(18,spec["footprint"][0]),max(14,spec["footprint"][1])]
w,d=spec["footprint"]
unit=float(spec["cell_size"]);th=float(spec["wall_thickness"])
corridor=max(w*unit*.30,3.9)
for op in spec["floors"][0]["exterior_openings"]:
    if op["side"]=="south" and not op.get("sill"):corridor=max(corridor,(op["offset"]+op["width"])*unit+.65)
corridor=min(corridor,w*unit-.6)
for floor in spec["floors"]:
    h=float(floor["height"])
    for side,length in (("east",d),("west",d),("north",w)):
        for offset in range(2,int(length)-2,4):
            floor["exterior_openings"].append(dict(side=side,offset=offset,width=1.2,height=1.4,sill=1.0))
    if family in ("castle","inn","house","manor","weapon_shop","item_shop"):
        floor["rooms"]=[dict(id="room_"+str(i),rect=[corridor/unit,y,w-corridor/unit-.2,d/3]) for i,y in enumerate((0,d/3,2*d/3))]
if not 0<th<unit or unit<=0: raise ValueError("invalid wall dimensions")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,center,size,parent):
    if min(size)<=0:return
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.parent=parent
    return o
groups={}
# Alternating stair lanes keep successive flights clear of one another.
def stair_geometry(level,z,base,group,lower):
    W=w*unit;D=d*unit;sw=min(1.4,W*.12);sd=min(6.5,D-3.6);x0=th+.35+(level%2)*(sw+.35);y0=1.8
    for a,b in ((0,x0),(x0+sw,W)):
        cube("floor_slab",((a+b)/2,D/2,z-th/2),(b-a,D,th),group)
    for a,b in ((0,y0),(y0+sd,D)):
        cube("floor_slab",(x0+sw/2,(a+b)/2,z-th/2),(sw,b-a,th),group)
    n=math.ceil((z-base)/.18)
    for i in range(n):
        rise=(z-base)*(i+1)/n;yy=y0+sd*((i+.5)/n if level%2 else 1-(i+.5)/n)
        cube("wood_stair_step",(x0+sw/2,yy,base+rise-.09),(sw,sd/n,.18),lower)
        if i%3==0:cube("wood_stair_rail_post",(x0+sw-.06,yy,base+rise+.45),(.08,.08,.9),lower)
    from mathutils import Vector
    def rail(a,b):
        a,b=Vector(a),Vector(b);delta=b-a
        o=cube("wood_stair_handrail",(a+b)/2,(.09,.09,delta.length),lower)
        o.rotation_mode="QUATERNION";o.rotation_quaternion=delta.to_track_quat("Z","Y")
    for xx in (x0+.06,x0+sw-.06):
        start=(xx,y0 if level%2 else y0+sd,base+.95)
        end=(xx,y0+sd if level%2 else y0,z+.95)
        rail(start,end)
        for i in range(0,n,3):
            yy=y0+sd*((i+.5)/n if level%2 else 1-(i+.5)/n)
            cube("wood_handrail_post",(xx,yy,base+(z-base)*(i+1)/n+.45),(.07,.07,.9),lower)
        cube("wood_landing_guard",(xx,y0+sd/2,z+.95),(.09,sd,.09),group)
        for i in range(math.ceil(sd/.8)+1):
            cube("wood_landing_guard_post",(xx,y0+sd*i/math.ceil(sd/.8),z+.45),(.07,.07,.9),group)
    return dict(level=level,rise=(z-base)/n,tread=sd/n,landing=1.8,width=sw)
stair_audit=[]
for floor in spec["floors"]:
    level=floor["level"];z=float(floor["elevation"]);h=float(floor["height"])
    if h<=th:raise ValueError("invalid floor height")
    group=bpy.data.objects.new(f"floor_{level}",None);bpy.context.collection.objects.link(group);groups[level]=group
    if level>=1 and family in ("castle","manor","inn","weapon_shop","item_shop"):
        stair_audit.append(stair_geometry(level,z,float(spec["floors"][level-1]["elevation"]),group,groups[level-1]))
    else:
        cube("floor_slab",(w*unit/2,d*unit/2,z-th/2),(w*unit,d*unit,th),group)
    for side in ("north","south","east","west"):
        horizontal=side in ("north","south");length=(w if horizontal else d)*unit
        openings=[]
        for o in floor.get("exterior_openings",[]):
            if o["side"]!=side:continue
            a=o["offset"]*unit;b=a+o["width"]*unit;low=float(o.get("sill",0));high=low+float(o["height"])
            if not 0<=low<high<=h:raise ValueError("opening height outside wall")
            openings.append((a,b,low,high))
        cuts=sorted({0,length,*[v for o in openings for v in o[:2]]})
        for a,b in zip(cuts,cuts[1:]):
            holes=sorted((lo,hi) for x,y,lo,hi in openings if x<(a+b)/2<y)
            intervals=[];cursor=0
            for lo,hi in holes:
                if lo>cursor:intervals.append((cursor,lo))
                cursor=max(cursor,hi)
            if cursor<h:intervals.append((cursor,h))
            for lo,hi in intervals:
                along=(a+b)/2;cross=th/2 if side in ("south","west") else (d if horizontal else w)*unit-th/2
                cube("wall_"+side,(along,cross,z+(lo+hi)/2) if horizontal else (cross,along,z+(lo+hi)/2),(b-a,th,hi-lo) if horizontal else (th,b-a,hi-lo),group)
    for room in floor["rooms"]:
        x,y,rw,rd=room["rect"]
        if level>=1 and family in ("castle","manor","inn","weapon_shop","item_shop"):continue
        cube("room_floor_"+room["id"],((x+rw/2)*unit,(y+rd/2)*unit,z+.005),(rw*unit,rd*unit,.01),group)
# Provisional architectural details; not measured from artwork.
for floor in spec["floors"]:
    z=float(floor["elevation"]);h=float(floor["height"]);g=groups[floor["level"]]
    W=w*unit;D=d*unit
    for x in (.25,W-.25):
        for y in (.25,D-.25):
            cube("stone_corner_pillar",(x,y,z+h/2),(.5,.5,h),g)
    for yy in (0,D):cube("stone_cornice",(W/2,yy,z+h),(W+.35,.35,.22),g)
    for xx in (0,W):cube("stone_cornice",(xx,D/2,z+h),(.35,D,.22),g)
    if family in ("castle","inn","house","manor","weapon_shop","item_shop"):
        for yy in (D/3,2*D/3):cube("stone_room_partition",((corridor+W)/2,yy,z+h/2),(W-corridor,.18,h),g)
        for yy in (D/6,D/2,5*D/6):
            for a,b in ((yy-D/6,yy-.65),(yy+.65,yy+D/6)):
                cube("wood_room_partition",(corridor,(a+b)/2,z+h/2),(.18,b-a,h),g)
    for op in floor.get("exterior_openings",[]):
        if not op.get("sill"):continue
        a=op["offset"]*unit;ww=op["width"]*unit;hh=op["height"];zz=z+op["sill"]+hh/2
        side=op["side"];horizontal=side in ("north","south");cross=D-th/2 if side=="north" else th/2 if side in ("south","west") else W-th/2
        for t in (a,a+ww):cube("wood_window_frame",(t,cross,zz) if horizontal else (cross,t,zz),(.12,.18,hh) if horizontal else (.18,.12,hh),g)
        for dz in (-hh/2,hh/2):cube("wood_window_frame",(a+ww/2,cross,zz+dz) if horizontal else (cross,a+ww/2,zz+dz),(ww,.18,.12) if horizontal else (.18,ww,.12),g)
    for opening in floor.get("exterior_openings",[]):
        if opening["side"]!="south" or opening.get("sill"):continue
        x=opening["offset"]*unit;ww=opening["width"]*unit;hh=opening["height"]
        floor.setdefault("parts",[]).append(dict(kind="door",id="metal_entry_door" if family=="castle" else "wood_entry_door",style="iron" if family=="castle" else "panel" if family in ("manor","church") else "plank",center=[x+ww/2,th/2,z+hh/2],size=[ww-.06,.12,hh-.04],hinge=[x+.03,th/2,z+hh/2]))
        for xx in (x-.12,x+ww+.12):
            cube("stone_door_trim",(xx,-.04,z+hh/2),(.24,.24,hh+.24),g)
        cube("stone_lintel",(x+ww/2,-.04,z+hh+.12),(ww+.48,.24,.24),g)
    # Review furnishings, scaled to the provisional room layout.
    family=spec["family"]
    if family=="church":
        for y in (D*.3,D*.45,D*.6,D*.75):
            for x in (W*.25,W*.75):
                cube("wood_bench",(x,y,z+.48),(W*.22,.48,.15),g)
                for dx in (-W*.09,W*.09):cube("wood_bench_leg",(x+dx,y,z+.2),(.15,.35,.4),g)
    if floor is spec["floors"][-1]:
        if spec["family"]=="castle":
            roofgroup=bpy.data.objects.new("floor_3",None);bpy.context.collection.objects.link(roofgroup)
            stair_audit.append(stair_geometry(3,z+h,z,roofgroup,g))
            g=roofgroup
            for x in (.15,W-.15):cube("stone_rooftop_parapet",(x,D/2,z+h+.5),(.3,D,1),g)
            for i in range(int(W)):
                if i%2==0:
                    for y in (0,D):cube("stone_battlement",(i+.5,y,z+h+.55),(.7,.55,.9),g)
        else:
            e=z+h+.12;r=min(W,D)*.28
            verts=[(-.35,-.35,e),(W+.35,-.35,e),(W+.35,D+.35,e),(-.35,D+.35,e),(W/2,-.35,e+r),(W/2,D+.35,e+r)]
            mesh=bpy.data.meshes.new("roof_mesh");mesh.from_pydata(verts,[],[(0,4,5,3),(4,1,2,5),(0,1,4),(3,5,2),(0,3,2,1)]);mesh.update()
            roof=bpy.data.objects.new("wood_gabled_roof",mesh);bpy.context.collection.objects.link(roof);roof.parent=g
# Family-specific provisional architecture; dimensions require artwork verification.
floor=spec["floors"][0];g=groups[floor["level"]];W=w*unit;D=d*unit;h=float(floor["height"]);family=spec["family"]
def detail(name,c,sz):return cube(name,c,sz,g)
def tower(x,y,r,height):
    detail("stone_tower",(x,y,height/2),(r,r,height))
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=r*.78,radius2=0,depth=r*1.4,location=(x,y,height+r*.7),rotation=(0,0,.785398))
    o=bpy.context.object;o.name="roof_tower_spire";o.parent=g
if family=="church":
    tower(W*.5,D*.82,min(W,D)*.24,h*2.4)
    detail("stone_altar",(W*.5,D*.86,.65),(W*.3,1.1,1.3))
    for y in (D*.2,D*.4,D*.6,D*.8):
        for x in (.15,W-.15):detail("stone_buttress",(x,y,h*.42),(.65,.7,h*.84))
elif family=="castle":
    for x in (-min(W,D)*.08,W+min(W,D)*.08):
        for y in (-min(W,D)*.08,D+min(W,D)*.08):tower(x,y,min(W,D)*.16,sum(float(fl["height"]) for fl in spec["floors"])+2.5)
elif family=="manor":
    for x in (W*.25,W*.75):
        detail("stone_portico_column",(x,-.65,h*.45),(.45,.45,h*.9))
    detail("stone_portico_entablature",(W*.5,-.65,h*.92),(W*.65,1.5,.35))
    detail("stone_entry_steps",(W*.5,-.65,.12),(W*.6,1.6,.24))
elif family in ("inn","weapon_shop","item_shop"):
    detail("wood_shop_canopy",(W*.5,-.65,h*.75),(W*.7,1.5,.18))
    for x in (W*.2,W*.8):detail("wood_canopy_post",(x,-1.1,h*.36),(.18,.18,h*.72))
    detail("wood_service_counter",(W*.5,D*.7,.55),(W*.45,.7,1.1))
elif family=="house":
    detail("stone_chimney",(W*.8,D*.7,h+min(W,D)*.28),(.65,.65,h*.85))
# Furnishing assemblies, provisional placement with a central circulation aisle.
for floor in spec["floors"]:
    g=groups[floor["level"]];z=float(floor["elevation"])
    def furnishing(name,x,y,zz,sx,sy,sz):
        # Reject furniture crossing room walls or intersecting unrelated furniture.
        box=(x-sx/2,y-sy/2,zz-sz/2,x+sx/2,y+sy/2,zz+sz/2)
        if box[0]<rx+.12 or box[1]<ry+.12 or box[3]>rx+rw-.12 or box[4]>ry+rd-.12:return None
        if any(all(min(box[i+3],q[i+3])-max(box[i],q[i])>.025 for i in range(3)) for q in occupied):return None
        occupied.append(box)
        return cube(name,(x,y,z+zz),(sx,sy,sz),g)
    occupied=[]
    for room in floor["rooms"]:
        rx,ry,rw,rd=[v*unit for v in room["rect"]]
        if min(rw,rd)<2:continue
        if family=="castle":
            level=floor["level"];cx=rx+rw*.65;cy=ry+rd*.5
            if level==0:
                furnishing("wood_guard_table",cx,cy,.8,2.4,1.1,.16)
                furnishing("fabric_hall_carpet",rx+rw*.4,cy,.025,min(4,rw*.6),max(1,rd*.8),.035)
            elif level==1:
                furnishing("wood_royal_bed",cx,cy,.35,1.8,2.2,.7)
                furnishing("fabric_royal_mattress",cx,cy,.8,1.7,2.1,.2)
                furnishing("wood_wardrobe",rx+rw*.85,cy,1.1,.7,1.8,2.2)
            else:
                furnishing("wood_writing_desk",cx,cy,.8,1.8,.9,.15)
                for k in range(5):furnishing("wood_library_shelf",rx+rw*.85,cy,.3+k*.4,.45,2.0,.08)
        for side in (.13,.87):
            x=rx+rw*side
            for t in (.22,.48,.74):
                y=ry+rd*t
                if family in ("weapon_shop","item_shop","inn"):
                    furnishing("wood_display_cabinet",x,y,.55,.65,1.1,1.1)
                    for j in range(3):
                        furnishing("wood_display_shelf",x,y,.95+j*.32,.65,1.1,.08)
                    for j in range(3):
                        furnishing("metal_display_item" if family=="weapon_shop" else "wood_supply_box",x,y-.32+j*.32,1.12,.18,.22,.24)
                elif family in ("manor","house"):
                    furnishing("wood_storage_chest",x,y,.35,.7,1.05,.7)
                    furnishing("fabric_runner",rx+rw*.5,y,.025,min(rw*.45,3),.8,.025)
                elif family in ("church","castle"):
                    furnishing("stone_pedestal",x,y,.35,.45,.45,.7)
                    furnishing("metal_candle_holder",x,y,.85,.16,.16,.3)
        if family in ("inn","manor","house"):
            for t in (.28,.72):
                x=rx+rw*t;y=ry+rd*.83
                furnishing("wood_bed_frame",x,y,.25,1.05,1.9,.5)
                furnishing("fabric_mattress",x,y,.56,1,1.8,.15)
                furnishing("fabric_pillow",x,y+.65,.69,.65,.35,.14)
# Lighting fixtures and exterior furnishings.
def lantern(x,y,z,g,post=False):
    if post:
        cube("metal_lamp_post",(x,y,z/2),(.12,.12,z),g)
        cube("stone_lamp_base",(x,y,.12),(.45,.45,.24),g)
    cube("metal_lantern_base",(x,y,z),(.34,.34,.09),g)
    cube("glass_lantern_body",(x,y,z+.23),(.24,.24,.4),g)
    for dx in (-.15,.15):
        for dy in (-.15,.15):cube("metal_lantern_frame",(x+dx,y+dy,z+.23),(.035,.035,.45),g)
    cube("metal_lantern_cap",(x,y,z+.48),(.4,.4,.1),g)
    light=bpy.data.lights.new("Warm lantern","POINT");light.color=(1,.65,.32);light.energy=1.2+((int(x*13+y*7)%7)*.12);light.shadow_soft_size=.35
    obj=bpy.data.objects.new("Warm lantern",light);bpy.context.collection.objects.link(obj);obj.location=(x,y,z+.23);obj.parent=g
for floor in spec["floors"]:
    g=groups[floor["level"]];z=float(floor["elevation"]);h=float(floor["height"])
    for y in range(2,int(D)-1,3):
        for x in (W-.45,):
            lantern(x,y,z+min(2.1,h-.65),g)
    for room in floor["rooms"]:
        rx,ry,rw,rd=[v*unit for v in room["rect"]]
        lantern(rx+rw*.5,ry+rd*.5,z+h-.85,g)
g=groups[0]
for x in (W*.18,W*.82):
    lantern(x,-2.2,2.5,g,True)
    cube("wood_outdoor_bench",(x,-3.5,.48),(1.6,.45,.12),g)
    for dx in (-.6,.6):cube("stone_bench_leg",(x+dx,-3.5,.22),(.2,.35,.44),g)
    cube("stone_planter",(x,-4.5,.3),(1.2,.65,.6),g)
add_parts(spec,groups,cube)
from placement_audit import resolve
collision_audit=resolve()
out.mkdir(parents=True,exist_ok=True)
(out/"collision-audit.json").write_text(json.dumps(collision_audit,indent=2))
(out/"stair-audit.json").write_text(json.dumps(stair_audit,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str((out/"building-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"building-review.glb").resolve()),export_format="GLB",export_animations=True,export_animation_mode="NLA_TRACKS")
(out/"audit.json").write_text(json.dumps({"status":"review_only","limitations":["parts require measured layout entries","blockout geometry only","animation export unverified","no materials or visual regression"]}))
