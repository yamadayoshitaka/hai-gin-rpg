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
    uv=mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        axes=sorted(range(3),key=lambda i:abs(poly.normal[i]))[:2]
        for li in poly.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv=(v[axes[0]],v[axes[1]])
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=c;o.parent=g
    return o
W,D=s["footprint"];groups={}
roof_slabs=[];required_displays=[];roof_holes=[]
roof_z=s["floors"][-1]["z"];hall_z=next(f["z"] for f in s["floors"] if any(r["id"]=="grand_hall" for r in f["rooms"]))
for f in s["floors"]:
    z=f["z"];h=f["height"];g=bpy.data.objects.new("floor_"+str(len(groups)),None);bpy.context.collection.objects.link(g);groups[z]=g;g["floor_elevation"]=z;g["floor_label"]={-8:"B2",-4:"B1",0:"1F",5:"2F",10:"3F",14:"4F",18:"5F",22:"6F",27:"Roof"}.get(z,str(z))
    holes=([[26,30,10,5]] if 0<z<roof_z else [])+([[42.3,33.25,2.4,2.4]] if z>-8 else [])+f.get("voids",[])+[t["rect"] for t in s["stairs"] if t["to"]==z]
    if z==roof_z:roof_holes=list(holes)
    xs=sorted({0,W,*[v for x,y,w,d in holes for v in (x,x+w)]});ys=sorted({0,D,*[v for x,y,w,d in holes for v in (y,y+d)]})
    for a,b in zip(xs,xs[1:]):
        for c,e in zip(ys,ys[1:]):
            if any(x<(a+b)/2<x+w and y<(c+e)/2<y+d for x,y,w,d in holes):continue
            slab=cube("stone_floor",((a+b)/2,(c+e)/2,z-.2),(b-a,e-c,.4),g)
            if z==roof_z:
                slab["castle_required_asset"]="roof_slab";roof_slabs.append((slab,(a,c,b,e)))
    if z==roof_z:continue
    for xx in range(3,int(W)-2,6):
        if abs(xx-W/2)<4 or (z==0 and min(xx,W-xx)<3.5):continue
        cube("stone_facade_buttress",(xx,.02,z+h/2),(.65,.85,h),g)
        cube("stone_facade_capital",(xx,-.12,z+h-.25),(.95,1.05,.35),g)
        cube("stone_facade_base",(xx,-.12,z+.18),(.95,1.05,.36),g)
        for dx in (-.24,.24):cube("stone_facade_pilaster_trim",(xx+dx,-.43,z+h/2),(.08,.09,max(.1,h-.85)),g)
        cube("stone_facade_cornice",(xx,-.15,z+h-.06),(1.12,1.12,.12),g)
        for zz in (z+.42,z+h-.48):
            cube("stone_facade_molding",(xx,-.18,zz),(.88,.96,.10),g)
        for dx in (-.16,0,.16):
            cube("stone_facade_fluting",(xx+dx,-.435,z+h/2),(.045,.055,max(.1,h-1.05)),g)
        for dx in (-.32,.32):
            for zz in (z+.56,z+h-.62):
                cube("stone_facade_carved_block",(xx+dx,-.47,zz),(.13,.12,.18),g)
        for k in range(5):
            cube("stone_facade_dentil",(xx+(k-2)*.17,-.55,z+h-.23),(.10,.15,.13),g)
    # Ground-floor corner tower access: reserve openings through both perimeter walls.
    def wall_segment(name,a,b,axis,fixed):
        spans=[(a,b)]
        if z==0:
            limit=D if axis=="y" else W
            for lo,hi in (((.25,2.65),(limit-2.65,limit-.25))+(((29.5,32.5),) if axis=="x" and abs(fixed-(D-.25))<.01 else ())):
                spans=[p for u,v in spans for p in ((u,min(v,lo)),(max(u,hi),v)) if p[1]-p[0]>.001]
        for u,v in spans:
            c=(fixed,(u+v)/2,z+h/2) if axis=="y" else ((u+v)/2,fixed,z+h/2)
            d=(.5,v-u,h) if axis=="y" else (v-u,.5,h)
            cube(name,c,d,g)
        if z==0:
            limit=D if axis=="y" else W
            for lo,hi in (((.25,2.65),(limit-2.65,limit-.25))+(((29.5,32.5),) if axis=="x" and abs(fixed-(D-.25))<.01 else ())):
                u,v=max(a,lo),min(b,hi)
                if v>u and h>2.5:
                    c=(fixed,(u+v)/2,z+(h+2.5)/2) if axis=="y" else ((u+v)/2,fixed,z+(h+2.5)/2)
                    d=(.5,v-u,h-2.5) if axis=="y" else (v-u,.5,h-2.5)
                    cube("stone_corner_passage_lintel",c,d,g)
    for x in (.25,W-.25):
        edges=[0]+[v for yy in range(5,int(D)-3,5) for v in (yy-.65,yy+.65)]+[D]
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            if i%2==0:wall_segment("stone_outer_wall",a,b,"y",x)
            else:
                cube("stone_window_sill",(x,(a+b)/2,z+.55),(.5,b-a,1.1),g)
                cube("stone_window_lintel",(x,(a+b)/2,z+(h+3)/2),(.5,b-a,h-3),g)
                for yy in (a+.1,(a+b)/2,b-.1):cube("metal_window_bar",(x,yy,z+2.05),(.09,.08,1.9),g)
                for zz in (z+1.15,z+2.95):cube("stone_window_frame",(x,(a+b)/2,zz),(.65,b-a+.18,.14),g)
    for i in range(math.ceil(W/3)):
        a=i*3;b=min(W,a+3)
        wall_segment("stone_north_wall",a,b,"x",D-.25)
    for a,b in ((0,W/2-2.5),(W/2+2.5,W)) if z==0 else ((0,19),(21,W)) if z in (5,14,22) else ((0,W),):
        for i in range(math.ceil((b-a)/3)):
            aa=a+i*3;bb=min(b,aa+3)
            wall_segment("stone_south_wall",aa,bb,"x",.25)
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
    for y in (7,13,19,25):
        cube("stone_grand_column",(x,y,5),(.9,.9,10),g)
        for zz,ww in ((.18,1.18),(.42,1.05),(9.65,1.05),(9.88,1.18)):
            cube("stone_grand_column_molding",(x,y,zz),(ww,ww,.18),g)
cube("fabric_grand_carpet",(24,16,.025),(5,22,.05),g)
for xx in (21.65,26.35):cube("brocade_carpet_border",(xx,16,.053),(.12,21.8,.012),g)
for yy in (5.15,26.85):cube("brocade_carpet_border",(24,yy,.053),(4.8,.12,.012),g)
cube("stone_throne_dais",(24,27,.25),(6,3,.5),g)
cube("stone_throne_step",(24,25.25,.125),(4,.5,.25),g)
cube("metal_throne_dais_edge",(24,25.53,.48),(5.8,.06,.045),g)
cube("wood_throne_seat",(24,27,.95),(1.4,1.2,.35),g)
for tx in (23.45,24.55):
    for ty in (26.55,27.45):
        cube("wood_throne_leg",(tx,ty,.6375),(.18,.18,.275),g)
cube("wood_throne_back",(24,27.5,1.85),(1.4,.25,2),g)
cube("fabric_throne_seat_pad",(24,27,1.16),(1.18,1.02,.10),g)
cube("fabric_throne_back_pad",(24,27.34,1.92),(1.12,.10,1.55),g)
for tx in (23.4,24.6):
    cube("metal_throne_back_trim",(tx,27.32,1.85),(.065,.07,1.9),g)
cube("metal_throne_crown_trim",(24,27.5,2.88),(1.4,.27,.08),g)
for tx in (23.3,24.7):
    cube("metal_throne_arm_cap",(tx,27,1.47),(.24,1.22,.045),g)
    cube("wood_throne_arm_support",(tx,26.55,1.25),(.16,.16,.34),g)
for x in (23.3,24.7):cube("wood_throne_arm",(x,27,1.35),(.2,1.2,.2),g)
# Castle-specific exterior and hall assemblies.
def cylinder(name,c,r,depth,g,vertices=24):
    # Equivalent closed cylinder, without operator-wide dependency updates.
    verts=[(r*math.cos(math.tau*i/vertices),r*math.sin(math.tau*i/vertices),z) for z in (-depth/2,depth/2) for i in range(vertices)]
    faces=[tuple(reversed(range(vertices))),tuple(range(vertices,2*vertices))]
    faces.extend((i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    uv=mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for j,li in enumerate(poly.loop_indices):
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            if poly.index<2:uv.data[li].uv=(.5+v.x/(2*r),.5+v.y/(2*r))
            else:uv.data[li].uv=((poly.index-2+(j in (1,2)))/vertices,float(j>=2))
        poly.use_smooth=poly.index>=2
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=c;o.parent=g;return o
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
                opening=delta<(1.05 if base==0 else .36) and base<roof_z
                low=base+(2.5 if opening else 0)
                top=base+height
                o=cube("stone_tower_wall",(x+3.2*math.cos(a),y+3.2*math.sin(a),(low+top)/2),(.68,.45,top-low),groups[base])
                o.rotation_euler.z=a+math.pi/2
        for base in [f["z"] for f in s["floors"] if f["z"]>=0]:
            cylinder("stone_tower_floor",(x,y,base-.15),3.35,.3,groups[base])
        cylinder("stone_tower_crown",(x,y,roof_z+3.8),3.6,.6,roof)
        # Curved slate spire with continuous metric UVs and raised eave/finial trim.
        rings=[(3.68,4.85),(3.48,5.25),(2.85,6.45),(2.16,7.9),(1.48,9.35),(.76,10.65),(.14,11.65)]
        concept=s.get("concept",{});height_scale=concept.get("spire_height",1);rings=[(r,4.85+(z-4.85)*height_scale) for r,z in rings]
        n=concept.get("spire_sides",64);verts=[(r*math.cos(k*math.tau/n),r*math.sin(k*math.tau/n),z) for r,z in rings for k in range(n)]
        faces=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(len(rings)-1) for k in range(n)]
        faces.append(tuple(reversed(range(n))));faces.append(tuple((len(rings)-1)*n+k for k in range(n)))
        mesh=bpy.data.meshes.new("roof_tower_spire");mesh.from_pydata(verts,[],faces);mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            if poly.index<(len(rings)-1)*n:
                j,k=divmod(poly.index,n)
                for li,u,v in zip(poly.loop_indices,(k/n,(k+1)/n,(k+1)/n,k/n),(rings[j][1],rings[j][1],rings[j+1][1],rings[j+1][1])):
                    uv.data[li].uv=(u*math.tau*3.4,v-4.85)
                poly.use_smooth=True
            else:
                for li in poly.loop_indices:
                    v=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(v.x,v.y)
        spire=bpy.data.objects.new("roof_tower_spire",mesh);bpy.context.collection.objects.link(spire);spire.location=(x,y,roof_z);spire.parent=roof
        spire["castle_required_asset"]="textured_spire";required_displays.append(spire)
        cylinder("metal_spire_eave",(x,y,roof_z+4.86),3.72,.12,roof,vertices=64)
        cylinder("metal_spire_finial",(x,y,roof_z+4.85+7.10*height_scale),.11,1.0,roof)
        cylinder("metal_spire_finial_base",(x,y,roof_z+4.85+6.80*height_scale),.23,.16,roof)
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
    fixture=bpy.data.objects.new("chandelier_fixture",None);bpy.context.collection.objects.link(fixture);fixture.parent=g;fixture["damage_group"]=fixture.name
    beam("metal_chandelier_chain",(24,y,10),(24,y,7),.08,fixture)
    for i in range(12):
        a=i*math.tau/12;b=(i+1)*math.tau/12
        beam("metal_chandelier_ring",(24+1.5*math.cos(a),y+1.5*math.sin(a),7),(24+1.5*math.cos(b),y+1.5*math.sin(b),7),.09,fixture)
        cylinder("wax_candle",(24+1.5*math.cos(a),y+1.5*math.sin(a),7.25),.065,.4,fixture,12)
    lamp=bpy.data.lights.new("chandelier_light","POINT");lamp.energy=240;lamp.color=(1,.85,.65);lamp.shadow_soft_size=1.15
    light=bpy.data.objects.new("chandelier_light",lamp);bpy.context.collection.objects.link(light);light.parent=fixture;light.location=(24,y,6.7)
    for part in fixture.children:part["fixture_group"]=fixture.name;part["damage_group"]=fixture.name
for x in (14,34):
    cube("fabric_royal_banner",(x,28.8,5.8),(1.8,.06,4),g)
    beam("metal_banner_rod",(x-1.1,28.8,7.9),(x+1.1,28.8,7.9),.1,g)
for x in (22,26):
    for y in (26,28.5):cylinder("wood_canopy_post",(x,y,2.1),.12,4.2,g)
cube("fabric_throne_canopy",(24,27.25,4.2),(4.4,3,.15),g)
for ob in hall_initial+[o for o in bpy.context.scene.objects if o not in hall_before]:
    if ob.name.startswith("chandelier_fixture"):continue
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
    for dy in (-d/2+.025,d/2-.025):
        cube("wood_table_edge_inlay",(x,y+dy,z+.885),(w-.06,.035,.01),g)
    for dx in (-w/2+.025,w/2-.025):
        cube("wood_table_edge_inlay",(x+dx,y,z+.885),(.035,d-.06,.01),g)
    for dx in (-w*.4,w*.4):
        for dy in (-d*.4,d*.4):cube("wood_table_leg",(x+dx,y+dy,z+.38),(.12,.12,.76),g)
    for dy in (-d*.36,d*.36):
        cube("wood_table_apron",(x,y+dy,z+.68),(w*.86,.08,.17),g)
    for dx in (-w*.36,w*.36):
        cube("wood_table_apron",(x+dx,y,z+.68),(.08,d*.72,.17),g)
    for dx in (-w*.4,w*.4):
        for dy in (-d*.4,d*.4):
            cube("wood_table_foot",(x+dx,y+dy,z+.055),(.17,.17,.11),g)
def shelf(x,y,z,g):
    for dx in (-.65,.65):cube("wood_bookcase_side",(x+dx,y,z+1.2),(.12,.55,2.4),g)
    cube("wood_bookcase_back",(x,y+.245,z+1.2),(1.3,.06,2.4),g)
    for dx in (-.43,0,.43):
        cube("wood_bookcase_back_panel",(x+dx,y+.207,z+1.2),(.38,.025,2.12),g)
    cube("wood_bookcase_cornice",(x,y,z+2.35),(1.42,.58,.10),g)
    for dx in (-.65,.65):
        cube("wood_bookcase_pilaster",(x+dx,y-.27,z+1.2),(.075,.045,2.18),g)
        for zz in (.12,2.26):cube("wood_bookcase_pilaster_cap",(x+dx,y-.27,z+zz),(.12,.07,.09),g)
    for k in range(5):
        cube("wood_bookcase_shelf",(x,y,z+.2+k*.5),(1.3,.55,.09),g)
        for j in range(6):
            h=.23+.025*((j+2*k)%5)
            bx=x-.5+j*.19
            bz=z+.245+k*.5+h/2
            cube("fabric_book",(bx,y,bz),(.13,.36,h),g)
            for dz in (-h*.32,h*.32):
                cube("metal_book_spine_band",(bx,y-.183,bz+dz),(.12,.012,.018),g)
def hearth(x,y,z,g):
    for dx in (-.85,.85):cube("stone_fireplace_pier",(x+dx,y,z+.85),(.4,.75,1.7),g)
    cube("stone_fireplace_mantel",(x,y,z+1.8),(2.2,.95,.22),g)
    cube("stone_fireplace_back",(x,y+.32,z+.85),(1.6,.18,1.7),g)
    for dx in (-.85,.85):
        for zz in (.15,1.48):cube("stone_fireplace_pier_molding",(x+dx,y,z+zz),(.46,.79,.12),g)
    for k in range(9):
        a=k*math.pi/8
        arch=cube("stone_fireplace_arch",(x+.68*math.cos(a),y-.32,z+.88+.68*math.sin(a)),(.22,.12,.25),g)
        arch.rotation_euler.y=-a
    cube("metal_fireplace_grate",(x,y,z+.14),(1.05,.48,.08),g)
def display_sword(x,y,z,g,key):
    parts=[cube("metal_armory_sword_blade",(x,y,z+.45),(.075,.035,.78),g),
           cube("metal_armory_sword_fuller",(x,y-.02,z+.46),(.018,.009,.65),g),
           cube("metal_armory_sword_crossguard",(x,y,z+.86),(.23,.075,.055),g),
           cylinder("wood_armory_sword_grip",(x,y,z+.98),.035,.19,g,12),
           cylinder("metal_armory_sword_pommel",(x,y,z+1.09),.048,.065,g,12)]
    tip=cube("metal_armory_sword_point",(x,y,z+.045),(.052,.029,.09),g)
    for v in tip.data.vertices:
        if v.co.z<0:v.co.x*=.12
    parts.append(tip)
    for ob in parts:ob["damage_group"]=key;ob["damageable"]=True
    return parts
placement_omissions=[]
for f in s["floors"]:
    z=f["z"];g0=groups[z]
    for room in f["rooms"]:
        x,y,w,d=room["rect"];role=room["id"]
        if role=="grand_hall":continue
        cube("wood_floor_inlay" if role in ("royal","library","council") else "stone_room_floor",(x+w/2,y+d/2,z+.025),(w-.4,d-.4,.04),g0)
        marker=bpy.data.objects.new("room_marker_"+role,None);bpy.context.collection.objects.link(marker);marker.parent=g0;marker.location=(x+w/2,y+d/2,z);marker["room_role"]=role;marker["room_width"]=w;marker["room_depth"]=d
        if role in ("royal","guest","library","office","study","council","chapel","dining"):
            color={"royal":"red","guest":"blue","library":"green","office":"blue","study":"green","council":"red","chapel":"purple","dining":"gold"}[role]
            cube("fabric_carpet_"+color,(x+w/2,y+d/2,z+.052),(min(w-2,5),min(d-2,7),.025),g0)
        before=set(g0.children)
        if role=="kitchen":
            hearth(x+w-2,y+d-1,z,g0)
            table(x+w-2,y+4,z,2.5,1.2,g0)
            for j in range(4):cylinder("metal_cooking_pot",(x+w-1.3,y+7+j*.85,z+1.025),.3,.45,g0)
            cube("wood_kitchen_counter",(x+w-1.3,y+8.3,z+.4),(1.2,4,.8),g0)
        elif role=="royal":
            cx=x+w-2;cy=y+d-3
            cube("wood_royal_bed",(cx,cy,z+.3),(2.2,3,.6),g0)
            cube("fabric_mattress",(cx,cy,z+.67),(2.1,2.9,.14),g0)
            cube("fabric_bed_cover",(cx,cy-.45,z+.78),(2.12,1.9,.08),g0)
            for dx in (-1,1):
                for dy in (-1.4,1.4):cylinder("wood_bed_post",(cx+dx,cy+dy,z+1.4),.1,2.8,g0)
            cube("fabric_bed_canopy",(cx,cy,z+2.8),(2.4,3.2,.12),g0)
            cube("wood_bed_headboard",(cx,cy+1.39,z+1.02),(2.05,.13,.85),g0)
            for dx in (-.52,.52):
                cube("fabric_bed_pillow",(cx+dx,cy+.95,z+.84),(.85,.55,.18),g0)
            for dx in (-1,1):
                for dy in (-1.4,1.4):
                    cylinder("metal_bed_post_cap",(cx+dx,cy+dy,z+2.72),.14,.12,g0)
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
        elif role in ("dining","office","laboratory","study","dressing","guest","chapel","armory","dungeon"):
            cx=x+w/2;cy=y+d/2
            if role=="dining":
                table(cx,cy,z,min(w-3,7),1.5,g0)
                table_width=min(w-3,7)
                seat_count=max(1,min(4,int(table_width/.95)))
                for j in range(seat_count):
                    for side in (-1,1):
                        xx=cx+(j-(seat_count-1)/2)*min(1.6,(table_width-.6)/max(1,seat_count-1));yy=cy+side*1.3
                        cube("wood_dining_bench",(xx,yy,z+.48),(1.2,.45,.12),g0)
                        for dx in (-.45,.45):cube("wood_bench_leg",(xx+dx,yy,z+.21),(.15,.4,.42),g0)
                        plate=cylinder("ceramic_dining_plate",(xx,cy+side*.45,z+.898),.19,.035,g0,32)
                        plate["damageable"]=True
                        if j==0 and side==1:cylinder("metal_dining_plate",(xx,cy+side*.45,z+.875),.205,.012,g0,32)
                        cup=cylinder("ceramic_dining_cup",(xx+.24,cy+side*.23,z+.958),.063,.15,g0,20)
                        cup["damageable"]=True
                        # Pewter cutlery is deformable, unlike ceramic tableware.
                        cube("metal_dining_knife",(xx-.25,cy+side*.45,z+.889),(.035,.20,.015),g0)
                        cube("metal_dining_fork",(xx+.25,cy+side*.49,z+.889),(.04,.19,.015),g0)
            elif role=="chapel":
                cube("stone_altar",(cx,y+d-2,z+.55),(2.4,1,1.1),g0)
                for j in range(3):
                    yy=y+2+j*2
                    cube("wood_pew_seat",(cx,yy,z+.5),(3,.55,.14),g0)
                    for dx in (-1.3,1.3):cube("wood_pew_leg",(cx+dx,yy,z+.22),(.18,.55,.44),g0)
            elif role=="dungeon":
                for j in range(13):cylinder("metal_cell_bar",(x+w-2,y+1+j*.45,z+1.35),.045,2.7,g0)
                for zz in (.15,1.35,2.55):cube("metal_cell_crossbar",(x+w-2,y+4.375,z+zz),(.12,4.05,.1),g0)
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
                cube("fabric_guest_pillow",(x+w-2,y+d-2.2,z+.82),(.85,.48,.16),g0)
                cube("wood_guest_headboard",(x+w-2,y+d-1.82,z+.96),(1.45,.12,.7),g0)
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
                    cube("fabric_chair_seat_pad",(cx,cy,z+.56),(.56,.56,.07),g0)
                    cube("fabric_chair_back_pad",(cx,cy+side*.22,z+1.02),(.48,.06,.48),g0)
                    for dx in (-.24,.24):
                        for dy in (-.24,.24):cube("wood_chair_leg",(cx+dx,cy+dy,z+.2),(.08,.08,.4),g0)
        # Role-specific small props: attach to the actual tabletop or cabinet, not to the room floor.
        if role in ("guard","armory"):
            for j in range(3):
                yy=y+(6+j*.8 if role=="guard" else 2+j*1.6)
                if yy<y+d-.45:display_sword(x+w-1.24,yy,z+.20,g0,f"sword_{z}_{role}_{x}_{j}")
        if role=="royal":
            cx=x+w-2;cy=y+d-3
            cube("wood_bed_footboard",(cx,cy-1.39,z+.52),(2.05,.12,.45),g0)
            for dx in (-.94,.94):
                cube("brocade_bed_cover_border",(cx+dx,cy-.45,z+.83),(.055,1.85,.025),g0)
            cube("fabric_bed_headboard_upholstery",(cx,cy+1.31,z+1.08),(1.72,.07,.58),g0)
        if role=="guest":
            cx=x+w-2;cy=y+d-3
            cube("fabric_guest_cover",(cx,cy-.35,z+.80),(1.37,1.48,.08),g0)
            cube("wood_guest_footboard",(cx,cy-1.18,z+.46),(1.42,.1,.35),g0)
        # Add props on supported surfaces before connected furniture placement.
        tables=[ob for ob in g0.children if ob not in before and ob.name.startswith("wood_table_top")]
        for ti,top in enumerate(tables):
            tx,ty,tz=top.location;surface=tz+max(v.co.z for v in top.data.vertices)
            if role in ("office","study","library","council"):
                cube("paper_desk_document",(tx-.25,ty,surface+.009),(.28,.39,.018),g0)
                cylinder("paper_desk_scroll",(tx+.19,ty,surface+.055),.055,.32,g0,12).rotation_euler.y=math.pi/2
                cylinder("ceramic_desk_inkpot",(tx+.39,ty+.18,surface+.045),.058,.09,g0,16)
                beam("wood_desk_quill",(tx+.40,ty+.18,surface+.075),(tx+.49,ty+.18,surface+.30),.013,g0)
            elif role in ("royal","guest","dressing"):
                cylinder("ceramic_bedside_pitcher",(tx-.18,ty,surface+.13),.105,.26,g0,20)
                cylinder("metal_bedside_tray",(tx+.19,ty,surface+.02),.12,.04,g0,20)
            elif role=="kitchen":
                cube("wood_kitchen_cutting_board",(tx,ty,surface+.025),(.48,.32,.05),g0)
                cube("metal_kitchen_knife",(tx+.18,ty,surface+.06),(.045,.22,.018),g0)
            elif role=="laboratory":
                cylinder("ceramic_alchemy_jar",(tx-.43,ty,surface+.12),.095,.24,g0,20)
                cylinder("ceramic_alchemy_bowl",(tx+.30,ty+.18,surface+.055),.12,.11,g0,24)
            elif role=="guard":
                cube("paper_guard_roster",(tx-.22,ty,surface+.01),(.32,.42,.02),g0)
                cylinder("metal_guard_mug",(tx+.22,ty,surface+.09),.08,.18,g0,16)
            if role in ("office","study","library","council","royal","guest"):
                # Candle fixture has a distinct break group and a support surface.
                px=tx;py=ty-.26;key=f"room_candle_{z}_{role}_{x}_{y}_{ti}"
                parts=[cylinder("metal_room_candle_base",(px,py,surface+.025),.075,.05,g0,16),
                       cylinder("wax_room_candle",(px,py,surface+.12),.035,.14,g0,16),
                       cylinder("flame_candle",(px,py,surface+.21),.016,.04,g0,10)]
                for ob in parts:ob["damage_group"]=key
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
                hits=sorted((p for p in pending if touch(boxes[ob],boxes[p]) or (ob.get("damage_group") and ob.get("damage_group")==p.get("damage_group"))),key=lambda p:p.name)
                group.extend(hits);pending.difference_update(hits)
            assemblies.append(group)
        occupied=[];doorx=x+w if x<12 else x;cy=y+d/2
        reserved=(doorx-2.1,cy-1.1,doorx+2.1,cy+1.1)
        def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
        candidates=[(0,0)]+[(i*.5,j*.5) for i in range(-int(w*2),int(w*2)+1) for j in range(-int(d*2),int(d*2)+1) if i or j]
        candidates.sort(key=lambda p:(p[0]**2+p[1]**2,p))
        for idx,group in enumerate(assemblies):
            bb=[boxes[o] for o in group];a=(min(b[0] for b in bb),min(b[1] for b in bb),max(b[3] for b in bb),max(b[4] for b in bb))
            found=False
            for dx,dy in candidates:
                b=(a[0]+dx,a[1]+dy,a[2]+dx,a[3]+dy)
                if b[0]<x+.25 or b[1]<y+.25 or b[2]>x+w-.25 or b[3]>y+d-.25:continue
                if overlap(b,reserved) or any(overlap(b,q) for q in occupied):continue
                for o in group:
                    o.location.x+=dx;o.location.y+=dy;o["furniture_assembly"]=f"{z}_{role}_{x}_{y}_{idx}"
                occupied.append(b);found=True;break
            if not found:
                for o in group:o["placement_unresolved"]=True
        # Remove unresolved furniture assemblies from circulation rather than leaving blockers.
        for ob in parts:
            if ob.get("placement_unresolved"):
                print("CLEARANCE OMIT",ob.name,flush=True)
                placement_omissions.append({"floor":z,"room":role,"object":ob.name,"reason":"no circulation-safe placement"})
                bpy.data.objects.remove(ob,do_unlink=True)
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
# Only hinged iron gate leaves are generated; no static gate braces.
# Room lighting fixtures, with bounded light intensity.
def mount_lantern(wall,yy,z,gg,side=-1,axis="x"):
    fixture=bpy.data.objects.new("castle_lantern_fixture",None)
    bpy.context.collection.objects.link(fixture)
    fixture.parent=gg
    fixture["damage_group"]=fixture.name
    fixture["fixture_axis"]=axis
    fixture["fixture_side"]=side
    gg=fixture
    xx=wall+side*.34
    cube("metal_lantern_wall_plate",(wall,yy,z+2.2),(.12,.26,.46),gg)
    cube("metal_lantern_bracket",(wall+side*.19,yy,z+1.96),(.42,.12,.14),gg)
    for dz in (-.25,.25):
        cube("metal_lantern_cap",(xx,yy,z+2.2+dz),(.32,.32,.07),gg)
    for dx in (-.135,.135):
        for dy in (-.135,.135):
            cube("metal_lantern_frame",(xx+dx,yy+dy,z+2.2),(.035,.035,.48),gg)
    glass=cube("lantern_warm_diffuser",(xx,yy,z+2.2),(.22,.22,.42),gg)
    mat=bpy.data.materials.get("lantern_warm_diffuser")
    if mat is None:
        mat=bpy.data.materials.new("lantern_warm_diffuser");mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(.85,.48,.16,1)
        bs.inputs["Emission Color"].default_value=(1,.48,.12,1)
        bs.inputs["Emission Strength"].default_value=1.2
    glass.data.materials.append(mat)
    for dz in (-.31,.31):
        cube("metal_lantern_trim",(xx,yy,z+2.2+dz),(.39,.39,.055),gg)
    cube("metal_lantern_finial",(xx,yy,z+2.57),(.09,.09,.12),gg)
    lamp=bpy.data.lights.new("castle_lantern","POINT");lamp.energy=85;lamp.color=(1,.82,.62);lamp.shadow_soft_size=.55
    ob=bpy.data.objects.new("castle_lantern",lamp);bpy.context.collection.objects.link(ob);ob.location=(xx+side*.22,yy,z+2.2);ob.parent=gg
    ob["fixture_group"]=fixture.name
    for part in fixture.children:
        part["damage_group"]=fixture.name
        part["fixture_group"]=fixture.name
    if axis=="y":
        # Rotate around the actual wall mount point, not the castle origin.
        for part in fixture.children:
            px,py,pz=part.location
            part.location=(yy-(py-yy),wall+(px-wall),pz)
            part.rotation_euler.z+=math.pi/2

for f in s["floors"]:
    z=f["z"]
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"]
        for yy in (y+2,y+d-2):
            if abs(yy-(y+d/2))<=.95:continue
            mount_lantern(x+w-.1,yy,z,groups[z])
        # Corridor side: mount on the opposite face of the room wall, away from its doorway.
        side=1 if x<12 else -1
        wall=x+w+.10 if side==1 else x-.10
        for yy in (y+1.65,y+d-1.65):
            if abs(yy-(y+d/2))>1.25:mount_lantern(wall,yy,z,groups[z],side)
        # Front/rear transverse passages: wall-mounted lights spaced at <= 6m.
        if w>=12:
            for edge,sign in ((y-.10,-1),(y+d+.10,1)):
                count=max(1,math.ceil((w-4)/6))
                for j in range(count):
                    xx=x+2+(w-4)*(j+.5)/count
                    mount_lantern(edge,xx,z,groups[z],sign,"y")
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
        if room["id"]=="dungeon":
            door=bpy.data.objects.new("iron_dungeon_entry",None);bpy.context.collection.objects.link(door);door.parent=groups[z];door.location=(xx,y+d/2-.72,z)
            door["interactive_door"]=True;door["hinge_pivot"]=True;door["door_sign"]=1 if x<12 else -1;door["room_role"]="dungeon"
            for j in range(7):
                part=cube("metal_dungeon_entry_bar",(0,.10+j*.205,1.15),(.09,.085,2.3),door)
                part["dynamicCollision"]=True;part["damage_group"]=door.name
            for zz in (.10,1.12,2.20):
                part=cube("metal_dungeon_entry_crossbar",(0,.72,zz),(.13,1.44,.12),door)
                part["dynamicCollision"]=True;part["damage_group"]=door.name
            for yy in (.04,1.40):
                part=cube("metal_dungeon_entry_frame",(0,yy,1.15),(.15,.10,2.3),door)
                part["dynamicCollision"]=True;part["damage_group"]=door.name
            lock=cube("metal_dungeon_entry_lock",(-.09,1.28,1.12),(.14,.18,.19),door);lock["damage_group"]=door.name
        else:
            door=cube("wood_room_door",(xx,y+d/2,z+1.15),(.12,1.44,2.3),groups[z])
            door["interactive_door"]=True
            door["room_role"]=room["id"]
            door["door_axis"]="z"
            for side in (-1,1):
                for dz in (.55,1.65):
                    panel=cube("wood_door_raised_panel",(side*.075,0,dz-1.15),(.035,1.12,.68),door)
                    panel["dynamicCollision"]=True
        for yy in (y+d/2-.8,y+d/2+.8):cube("stone_door_jamb",(xx,yy,z+1.2),(.3,.16,2.4),groups[z])
    for x in (.25,W-.25):
        for y in range(5,int(D)-3,5):
            for yy in (y-.75,y+.75):cube("stone_window_jamb",(x,yy,z+2.05),(.65,.15,1.9),groups[z])
            cube("stone_window_ledge",(x,y,z+1.08),(.8,1.6,.16),groups[z])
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
# Entrance garden and carved facade details.
for xx in (8,16,32,40):
    cube("stone_garden_planter",(xx,-4,.3),(3,2,.6),groups[0])
    cube("grass_garden_bed",(xx,-4,.62),(2.7,1.7,.12),groups[0])
    for dx in (-1.4,1.4):cube("stone_planter_rim",(xx+dx,-4,.65),(.2,2,.14),groups[0])
    for dy in (-.9,.9):cube("stone_planter_rim",(xx,-4+dy,.65),(2.6,.2,.14),groups[0])
    for dx in (-.85,0,.85):
        cylinder("wood_garden_stem",(xx+dx,-4,.83),.025,.4,groups[0],8)
        for k in range(5):
            ang=k*math.tau/5
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.095,location=(xx+dx+.085*math.cos(ang),-4+.085*math.sin(ang),1.04))
            petal=bpy.context.object;petal.name="fabric_flower_petal";petal.parent=groups[0];petal.scale=(1,1,.45)
    cylinder("stone_statue_plinth",(xx,-7,.45),.65,.9,groups[0])
    cylinder("stone_statue_body",(xx,-7,1.6),.32,1.4,groups[0])
    cylinder("stone_statue_plinth_trim",(xx,-7,.91),.72,.12,groups[0])
    cylinder("stone_statue_robe_base",(xx,-7,1.02),.43,.24,groups[0])
    for dx in (-.34,.34):
        beam("stone_statue_arm",(xx+dx,-7,2.04),(xx+dx*.72,-7.12,1.42),.13,groups[0])
    cylinder("stone_statue_collar",(xx,-7,2.27),.23,.12,groups[0])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.26,location=(xx,-7,2.55))
    ob=bpy.context.object;ob.name="stone_statue_head";ob.parent=groups[0]
cube("stone_garden_walk",(24,-5,-.12),(6,10,.24),groups[0])
# Perimeter gardens outside tower footprints; keep a continuous clear walking lane.
for side in (-1,1):
    gx=-8 if side<0 else W+8
    cube("stone_garden_walk",(gx,D/2,-.12),(3,D+19,.24),groups[0])
    for yy in range(5,int(D)-3,6):
        px=gx+side*3
        cube("stone_garden_planter",(px,yy,.25),(2.4,3,.5),groups[0])
        cube("grass_garden_bed",(px,yy,.52),(2.1,2.7,.08),groups[0])
        cylinder("wood_tree_trunk",(px,yy,1.3),.15,1.6,groups[0])
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.95,location=(px,yy,2.5))
        ob=bpy.context.object;ob.name="foliage_garden_tree";ob.parent=groups[0]
        ob.scale=(.85,.85,1.15)
        for k in range(5):
            a=k*math.tau/5
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.58,location=(px+.55*math.cos(a),yy+.55*math.sin(a),2.35+.12*(k%2)))
            crown=bpy.context.object;crown.name="foliage_garden_crown";crown.parent=groups[0]
            for poly in crown.data.polygons:poly.use_smooth=True
            crown.scale=(.85+.08*(k%3),1.05-.06*(k%3),.85+.12*(k%2))
            beam("wood_tree_branch",(px,yy,1.45),(px+.43*math.cos(a),yy+.43*math.sin(a),1.96),.055,groups[0])
        for k in range(12):
            a=k*math.tau/12
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.16,location=(px+.54*math.cos(a),yy+.54*math.sin(a),2.15+.16*math.sin(3*a)))
            leaf=bpy.context.object;leaf.name="foliage_garden_leaf_cluster";leaf.parent=groups[0];leaf.scale=(1.25,.8,1.1)
            for poly in leaf.data.polygons:poly.use_smooth=True
for yy in (-8,D+8):
    cube("stone_garden_walk",(W/2,yy,-.12),(W+19,3,.24),groups[0])
for xx in range(6,int(W)-4,6):
    if abs(xx-W/2)<4:continue
    cube("stone_garden_planter",(xx,D+12,.25),(3,2,.5),groups[0])
    cube("grass_garden_bed",(xx,D+12,.52),(2.7,1.7,.08),groups[0])
    for dx in (-.85,0,.85):
        for dy in (-.45,.45):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.28,location=(xx+dx,D+12+dy,.78))
            shrub=bpy.context.object;shrub.name="foliage_garden_shrub";shrub.parent=groups[0];shrub.scale=(1,.85,1.15)
            for poly in shrub.data.polygons:poly.use_smooth=True
# Continuous garden circuit, with furniture outside the three-metre walking lane.
g=groups[0]
def garden_bench(x,y,angle):
    def piece(name,dx,dy,z,size):
        ob=cube(name,(x+dx*math.cos(angle)-dy*math.sin(angle),y+dx*math.sin(angle)+dy*math.cos(angle),z),size,g)
        ob.rotation_euler.z=angle
        return ob
    for dx in (-.72,.72):
        piece("metal_garden_bench_leg",dx,0,.23,(.12,.48,.46))
        piece("metal_garden_bench_back_support",dx,.24,.72,(.09,.09,.64))
    for dy in (-.18,0,.18):piece("wood_garden_bench_seat",0,dy,.48,(1.85,.15,.08))
    for z in (.72,.89):piece("wood_garden_bench_back",0,.24,z,(1.85,.07,.13))
def garden_lamp(x,y):
    fixture=bpy.data.objects.new("castle_lantern_fixture_garden",None)
    bpy.context.collection.objects.link(fixture);fixture.parent=g
    cylinder("stone_garden_lamp_base",(x,y,.12),.25,.24,fixture,16)
    cylinder("metal_garden_lamp_post",(x,y,1.35),.075,2.5,fixture,12)
    cube("metal_garden_lamp_frame",(x,y,2.65),(.34,.34,.12),fixture)
    cube("glass_garden_lamp_globe",(x,y,2.87),(.25,.25,.36),fixture)
    cylinder("metal_garden_lamp_cap",(x,y,3.08),.24,.12,fixture,12)
    lamp=bpy.data.lights.new("garden_lamp_light","POINT");lamp.energy=95;lamp.color=(1,.84,.62);lamp.shadow_soft_size=.35
    light=bpy.data.objects.new("garden_lamp_light",lamp);bpy.context.collection.objects.link(light);light.parent=fixture;light.location=(x,y,2.87)
    fixture["damage_group"]=fixture.name
    for ob in fixture.children:ob["fixture_group"]=fixture.name;ob["damage_group"]=fixture.name
for side in (-1,1):
    gx=-8 if side<0 else W+8
    for yy in range(8,int(D)-2,8):
        garden_bench(gx+side*2.05,yy,side*math.pi/2)
    for yy in range(0,int(D)+1,10):garden_lamp(gx+side*2.15,yy)
# Courtyard north exit connects to the rear garden circuit.
cube("stone_garden_walk",(31,(35+D+8)/2,-.12),(3,max(1,D+8-35),.24),groups[0])
# Rear garden fountain plaza, outside the continuous perimeter route.
fx,fy=W/2,D+15
cube("stone_garden_fountain_plaza",(fx,fy,-.12),(8,8,.24),g)
cube("stone_garden_walk",(fx,D+11.5,-.12),(3,7,.24),g)
cylinder("stone_fountain_base",(fx,fy,.25),1.7,.5,g,32)
cylinder("stone_fountain_column",(fx,fy,.9),.35,1.3,g,24)
cylinder("stone_fountain_bowl",(fx,fy,1.55),.85,.18,g,32)
water=cylinder("water_fountain_surface",(fx,fy,1.67),.65,.025,g,32)
water["decorative_water"]=True
mat=bpy.data.materials.get("castle_fountain_water")
if mat:water.data.materials.append(mat)
for k in range(24):
    a=k*math.tau/24;b=(k+1)*math.tau/24
    beam("stone_fountain_rim",(fx+.77*math.cos(a),fy+.77*math.sin(a),1.69),(fx+.77*math.cos(b),fy+.77*math.sin(b),1.69),.12,g)
for side in (-1,1):
    garden_bench(fx+side*3,fy,side*math.pi/2)
    garden_lamp(fx+side*3.5,fy+2.5)
for yy,side in ((-8,-1),(D+8,1)):
    for xx in (W*.25,W*.75):garden_bench(xx,yy+side*2.05,0 if side>0 else math.pi)
    for xx in (W*.12,W*.38,W*.62,W*.88):garden_lamp(xx,yy+side*2.15)
for xx in (20.8,27.2):
    cylinder("stone_gate_column",(xx,-.45,2.4),.48,4.8,groups[0])
    cylinder("stone_gate_capital",(xx,-.45,4.7),.7,.35,groups[0])
# Associate guard rails and posts into local destruction bays.
for ob in list(bpy.context.scene.objects):
    if ob.type=="MESH" and any(k in ob.name for k in ("stone_baluster","stone_atrium_baluster","stone_opening_baluster")):
        bpy.data.objects.remove(ob,do_unlink=True)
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
    for i in range(9):cube("metal_gate_bar",(-side*(.12+i*.27),0,2),(.09,.13,4),pivot)
    for zz in (.2,1.8,3.8):cube("metal_gate_crossbar",(-side*1.2,0,zz),(2.4,.16,.12),pivot)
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
        if role in ("dungeon","office","armory"):
            # A narrow service counter against the back wall, not in the entry aisle.
            cx=x+min(1.1,w*.22);cy=y+d-.65
            if w>=5 and d>=5:
                key=f"service_counter_{z}_{role}_{x}_{y}"
                pieces=[cube("wood_service_counter_top",(cx,cy,z+1.05),(1.65,.65,.12),gg),cube("wood_service_counter_front",(cx,cy+.22,z+.52),(1.55,.12,.93),gg),cube("wood_service_counter_base",(cx,cy,z+.08),(1.60,.58,.16),gg)]
                for dx in (-.72,.72):pieces.append(cube("wood_service_counter_side",(cx+dx,cy,z+.53),(.12,.58,.94),gg))
                for ob in pieces:ob["damage_group"]=key;ob["furniture_assembly"]=key
        if role=="dungeon":
            pivot=bpy.data.objects.new("iron_cell_door",None);bpy.context.collection.objects.link(pivot);pivot.parent=gg;pivot.location=(x+w-2,y+1,z);pivot["interactive_door"]=True;pivot["hinge_pivot"]=True
            for j in range(5):cube("metal_cell_door_bar",(0,j*.27,1.35),(.09,.09,2.7),pivot)
            for zz in (.15,1.35,2.55):cube("metal_cell_door_frame",(0,.675,zz),(.12,1.35,.12),pivot)
            pivot["door_sign"]=1
            for part in pivot.children:part["damage_group"]=pivot.name;part["dynamicCollision"]=True
            for ob in list(gg.children):
                if ob.name.startswith("metal_cell_bar") and abs(ob.location.x-(x+w-2))<.1 and y+.9<=ob.location.y<y+2.25:bpy.data.objects.remove(ob,do_unlink=True)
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
        bx=21.0 if z==5 and xx>W/2-2.5 else xx
        beam("stone_balcony_bracket",(bx,.1,z-2),(bx,-3.5,z-.3),.45,gg)
    for i in range(17):
        cube("stone_balcony_baluster",(16+i*.5,-3.9,z+.5),(.18,.18,1),gg)
    cube("stone_balcony_handrail",(20,-3.9,z+1.05),(8,.25,.2),gg)
    door=bpy.data.objects.new("balcony_door_hinge",None);bpy.context.collection.objects.link(door);door.parent=gg;door.location=(19,.25,z);door["interactive_door"]=True;door["hinge_pivot"]=True;door["door_sign"]=1
    cube("wood_balcony_door",(1,0,1.2),(1.94,.14,2.4),door)
# Open sky courtyard in the rear central circulation zone.
gg=groups[0]
cube("stone_courtyard_paving",(31,32.5,.025),(10,5,.05),gg)
cylinder("stone_fountain_base",(31,32.5,.3),1.6,.6,gg)
cylinder("stone_fountain_column",(31,32.5,.95),.32,1.3,gg)
cylinder("stone_fountain_bowl",(31,32.5,1.6),.85,.2,gg)
for xx in (27,35):
    for yy in (31,34):
        cube("stone_planter",(xx,yy,.35),(1.1,1.1,.7),gg)
        cylinder("wood_tree_trunk",(xx,yy,1.1),.12,1.5,gg)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.8,location=(xx,yy,2))
        ob=bpy.context.object;ob.name="foliage_courtyard_tree";ob.parent=gg
        ob.scale=(.78,.78,1.2)
        for k in range(5):
            a=k*math.tau/5
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.42,location=(xx+.42*math.cos(a),yy+.42*math.sin(a),2+.12*(k%2)))
            crown=bpy.context.object;crown.name="foliage_courtyard_crown";crown.parent=gg
            for poly in crown.data.polygons:poly.use_smooth=True
            crown.scale=(.85+.08*(k%3),1.05-.06*(k%3),.85+.12*(k%2))
for z in groups:
    if z<=0:continue
    for xx in (26,36):cube("stone_courtyard_guard",(xx,32.5,z+.55),(.16,5,1.1),groups[z])
    for yy in (30,35):cube("stone_courtyard_guard",(31,yy,z+.55),(10,.16,1.1),groups[z])
# Fountain water surfaces and carved rim details, kept within existing footprints.
for fx,fy,base,gg in [(10,-11,1.55,groups[0]),(38,-11,1.55,groups[0]),(31,32.5,1.6,groups[0])]:
    water=cylinder("water_fountain_surface",(fx,fy,base+.12),.65,.025,gg,32)
    water["decorative_water"]=True
    for i in range(24):
        a=i*math.tau/24;b=(i+1)*math.tau/24
        beam("stone_fountain_rim",(fx+.77*math.cos(a),fy+.77*math.sin(a),base+.14),(fx+.77*math.cos(b),fy+.77*math.sin(b),base+.14),.12,gg)
    mat=bpy.data.materials.get("castle_fountain_water")
    if mat is None:
        mat=bpy.data.materials.new("castle_fountain_water");mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(.035,.22,.28,1)
        bs.inputs["Roughness"].default_value=.16
        bs.inputs["Metallic"].default_value=.18
        mat.diffuse_color=(.035,.22,.28,1)
    water.data.materials.append(mat)
# Enclosed rope lift at the upper-right landing of the castle map.
LIFT_X,LIFT_Y=43.5,34.45
lift=bpy.data.objects.new("medieval_lift",None);bpy.context.collection.objects.link(lift);lift.parent=groups[-8];lift.location=(LIFT_X,LIFT_Y,-8);lift["lift_platform"]=True;lift["lift_stops"]=json.dumps([f["z"] for f in s["floors"]])
cube("wood_lift_platform",(0,0,.1),(2,2,.2),lift)
for dx in (-.9,.9):
    for dy in (-.9,.9):cube("wood_lift_post",(dx,dy,1.1),(.12,.12,2),lift)
    beam("metal_lift_rope",(LIFT_X+dx,LIFT_Y,-6),(LIFT_X+dx,LIFT_Y,roof_z+1),.045,groups[0])
# Stone shaft enclosure, with a west-facing landing opening.
for f in s["floors"]:
    z=f["z"];gg=groups[z];h=f["height"] if z!=roof_z else 2.5
    for yy in (LIFT_Y-1.28,LIFT_Y+1.28):
        cube("stone_lift_shaft_wall",(LIFT_X,yy,z+h/2),(2.56,.16,h),gg)
    cube("stone_lift_shaft_wall",(LIFT_X+1.28,LIFT_Y,z+h/2),(.16,2.56,h),gg)
    gate=cube("metal_lift_safety_gate",(LIFT_X-1.2,LIFT_Y,z+.65),(.12,2.4,1.3),gg)
    gate["lift_safety_gate"]=True;gate["lift_stop"]=z;gate["lift_gate_axis"]="x"
# Recessed gallery decoration on solid perimeter wall spans, clear of doorways.
for f in s["floors"]:
    z=f["z"]
    if z<0 or z==roof_z:continue
    gg=groups[z]
    for side in (0,1):
        x=.54 if side==0 else W-.54
        sign=1 if side==0 else -1
        for j in range(7,int(D)-4,10):
            key=f"gallery_{z}_{side}_{j}"
            parts=[cube("wood_gallery_picture_back",(x,j,z+2.05),(.08,1.32,1.02),gg)]
            for yy in (j-.69,j+.69):
                parts.append(cube("metal_gallery_frame",(x+sign*.06,yy,z+2.05),(.09,.08,1.14),gg))
            for zz in (z+1.51,z+2.59):
                parts.append(cube("metal_gallery_frame",(x+sign*.06,j,zz),(.09,1.46,.08),gg))
            # Original stylized landscape relief in a framed panel.
            for k,(color,yy,zz,ww,hh) in enumerate([((.12,.24,.38,1),0,0,1.24,.92),((.35,.48,.30,1),0,-.28,1.24,.34),((.23,.32,.25,1),-.32,-.08,.52,.38),((.62,.45,.22,1),.34,.20,.18,.18)]):
                ob=cube("painting_gallery_landscape",(x+sign*(.05+k*.008),j+yy,z+2.05+zz),(.012,ww,hh),gg)
                name="gallery_pigment_"+str(k)
                mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
                mat.diffuse_color=color;mat.use_nodes=True
                mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=color
                ob.data.materials.append(mat);parts.append(ob)
            for ob in parts:
                ob["damageable"]=True;ob["damage_group"]=key
            if j%20==7:
                xx=x+sign*.30
                ob=cube("stone_gallery_display_shelf",(xx,j+1.25,z+1.05),(.42,.65,.10),gg)
                ob["damageable"]=True
                ob=cylinder("ceramic_gallery_vase",(xx,j+1.25,z+1.32),.16,.44,gg,20)
                ob["damageable"]=True
# Recessed ornamental frames and courtyard paths.
for f in s["floors"]:
    z=f["z"]
    if z<0 or z==roof_z:continue
    gg=groups[z]
    for side in (0,1):
        x=.54 if side==0 else W-.54
        sign=1 if side==0 else -1
        for j in range(7,int(D)-4,10):
            key=f"gallery_{z}_{side}_{j}"
            for yy in (j-.69,j+.69):
                for zz in (z+1.51,z+2.59):
                    ob=cube("metal_gallery_frame_rosette",(x+sign*.12,yy,zz),(.07,.16,.16),gg)
                    ob["damageable"]=True;ob["damage_group"]=key
for xx in (28.7,33.3):
    cube("stone_courtyard_access_paving",(xx,32.5,.065),(1.25,5,.03),groups[0])
# Original reusable painted canvases: packed image textures survive GLB export.
import random
for variant in range(4):
    rng=random.Random(910+variant)
    size=512
    img=bpy.data.images.new("castle_gallery_canvas_%d"%variant,width=size,height=size,alpha=False)
    pixels=[]
    for iy in range(size):
        y=iy/(size-1)
        for ix in range(size):
            x=ix/(size-1)
            ridge=.40+.09*math.sin(x*13+variant)+.045*math.sin(x*31+variant)
            near=.24+.045*math.sin(x*18+variant)
            if y<near:rgb=(.15,.22,.12)
            elif y<ridge:rgb=(.24,.30,.25)
            else:rgb=(.22+.25*(1-y),.35+.24*(1-y),.48+.16*(1-y))
            if (x-.74)**2+(y-.77)**2<.003:rgb=(.91,.71,.35)
            grain=rng.uniform(-.025,.025)+.012*math.sin(ix*2.1)*math.sin(iy*2.1)
            pixels.extend([max(0,min(1,v+grain)) for v in rgb]+[1])
    img.pixels.foreach_set(pixels);img.pack()
    mat=bpy.data.materials.new("castle_canvas_%d"%variant);mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.87
    tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=img
    mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"])
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH" or not ob.name.startswith("painting_gallery_landscape") or abs(ob.dimensions.y-1.24)>.02 or abs(ob.dimensions.z-.92)>.02:continue
        if int(round(ob.location.y))//10%4!=variant:continue
        ob.data.materials.clear();ob.data.materials.append(mat)
        for poly in ob.data.polygons:
            for li in poly.loop_indices:
                v=ob.data.vertices[ob.data.loops[li].vertex_index].co
                ob.data.uv_layers.active.data[li].uv=(v.y/1.24+.5,v.z/.92+.5)
        ob.location.x+=.04 if ob.location.x<W/2 else -.04
# Recessed wall heraldry, away from corner openings and floor clearance.
for f in s["floors"]:
    z=f["z"]
    if z<0 or z==roof_z:continue
    gg=groups[z]
    for side in (0,1):
        x=.64 if side==0 else W-.64
        for yy in range(12,int(D)-5,10):
            shield=cube("metal_gallery_heraldic_shield",(x,yy,z+2.1),(.12,.48,.64),gg)
            shield["damageable"]=True;shield["castle_required_asset"]="gallery_shield";required_displays.append(shield)
            for dz in (-.18,.18):
                ob=cube("brocade_gallery_heraldry",(x+(.07 if side==0 else -.07),yy,z+2.1+dz),(.035,.30,.08),gg)
                ob["damageable"]=True
# Wall-mounted shield displays and practice equipment in guard/armory rooms.
# North wall positions keep the room doorway, circulation and lift approach clear.
def training_shield(cx,cy,cz,g,key):
    profile=[(-.33,.32),(.33,.32),(.33,-.03),(.22,-.26),(0,-.42),(-.22,-.26),(-.33,-.03)]
    verts=[(x,y,z) for y in (-.065,.065) for x,z in profile]
    n=len(profile)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new("training_shield_profile");mesh.from_pydata(verts,[],faces);mesh.update()
    uv=mesh.uv_layers.new(name="UVMap")
    for p in mesh.polygons:
        for li in p.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv=(v.x+.5,v.z+.5)
    shield=bpy.data.objects.new("wood_training_shield",mesh);bpy.context.collection.objects.link(shield);shield.parent=g;shield.location=(cx,cy,cz)
    shield["castle_required_asset"]="training_shield";required_displays.append(shield)
    parts=[shield]
    for i,(xx,zz) in enumerate(profile):
        nx,nz=profile[(i+1)%n]
        ob=beam("metal_training_shield_rim",(cx+xx,cy-.075,cz+zz),(cx+nx,cy-.075,cz+nz),.026,g)
        if ob is not None:parts.append(ob)
    parts.append(cube("metal_training_shield_boss",(cx,cy-.11,cz),(.20,.09,.20),g))
    for ob in parts:
        ob["damageable"]=True;ob["damage_group"]=key
for f in s["floors"]:
    z=f["z"];gg=groups[z]
    for room in f["rooms"]:
        role=room["id"]
        if role not in ("guard","armory","training"):continue
        x,y,w,d=room["rect"]
        for j in range(3):
            training_shield(x+w*.47+j*1.05,y+d-.26,z+2.0,gg,f"training_shield_{z}_{role}_{j}")
        if role in ("guard","training"):
            for j in range(2):
                cx=x+1.25+j*1.25;cy=y+d-1.05
                key=f"training_dummy_{z}_{role}_{j}"
                parts=[cube("wood_training_dummy_base",(cx,cy,z+.08),(.72,.66,.16),gg),
                       cube("wood_training_dummy_post",(cx,cy,z+.73),(.14,.14,1.35),gg),
                       cube("fabric_training_dummy_body",(cx,cy,z+1.12),(.48,.31,.72),gg),
                       cube("wood_training_dummy_crossbar",(cx,cy,z+1.28),(.88,.13,.13),gg)]
                for ob in parts:
                    ob["damageable"]=True;ob["damage_group"]=key
# Authored procedural surface design, shared by material family.
surface_specs={
    "ceramic":((.46,.43,.36,1),(.83,.80,.70,1),.28,0,32,.003),
    "paper":((.43,.33,.20,1),(.85,.77,.58,1),.88,0,45,.002),
    "wax":((.56,.45,.27,1),(.88,.80,.61,1),.62,0,18,.001),
    "flame":((.95,.28,.04,1),(1,.80,.20,1),.45,0,12,0),
    "wood":((.20,.105,.055,1),(.46,.30,.16,1),.73,0,3.5,.035),
    "stone":((.32,.30,.27,1),(.62,.59,.54,1),.84,0,6.5,.018),
    "roof":((.065,.095,.14,1),(.25,.34,.43,1),.70,.05,16,.025),
    "metal":((.12,.08,.035,1),(.55,.32,.12,1),.38,.8,35,.012),
    "fabric":((.12,.018,.025,1),(.42,.07,.09,1),.85,0,95,.018),
    "brocade":((.22,.10,.025,1),(.72,.48,.15,1),.62,.15,75,.009),
    "grass":((.025,.065,.012,1),(.19,.32,.055,1),.92,0,65,.025),
    "foliage":((.018,.055,.012,1),(.12,.27,.045,1),.78,0,38,.018),
}
for family,(dark,light,rough,metallic,scale,bump) in surface_specs.items():
    if family in ("stone","roof") and s.get("concept"):
        tint=s["concept"]["stone_tint"];dark=tuple(min(.95,dark[i]*tint[i]) for i in range(3))+(1,);light=tuple(min(.95,light[i]*tint[i]) for i in range(3))+(1,)
    mat=bpy.data.materials.new("castle_surface_"+family);mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Base Color"].default_value=tuple((a+b)/2 for a,b in zip(dark,light))
    mat.diffuse_color=bs.inputs["Base Color"].default_value[:]
    if family=="flame":
        bs.inputs["Emission Color"].default_value=(1,.46,.09,1)
        bs.inputs["Emission Strength"].default_value=3.0
    coord=nodes.new("ShaderNodeTexCoord");noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=scale
    mapping=nodes.new("ShaderNodeVectorMath");mapping.operation="MULTIPLY";mapping.inputs[1].default_value=(8,8,.5) if family=="wood" else (1,1,1)
    links.new(coord.outputs["Object"],mapping.inputs[0]);links.new(mapping.outputs["Vector"],noise.inputs["Vector"])
    ramp=nodes.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=dark;ramp.color_ramp.elements[1].color=light
    links.new(noise.outputs["Fac"],ramp.inputs[0]);links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    noise.inputs["Detail"].default_value=5
    noise.inputs["Roughness"].default_value=.68
    bn=nodes.new("ShaderNodeBump");bn.inputs["Strength"].default_value=.35;bn.inputs["Distance"].default_value=bump
    micro=nodes.new("ShaderNodeTexNoise")
    micro.inputs["Scale"].default_value=scale*4
    micro.inputs["Detail"].default_value=2
    links.new(mapping.outputs["Vector"],micro.inputs["Vector"])
    fine=nodes.new("ShaderNodeBump")
    fine.inputs["Strength"].default_value=.27
    fine.inputs["Distance"].default_value=bump*.25
    links.new(micro.outputs["Fac"],fine.inputs["Height"])
    links.new(fine.outputs["Normal"],bn.inputs["Normal"])
    links.new(noise.outputs["Fac"],bn.inputs["Height"]);links.new(bn.outputs["Normal"],bs.inputs["Normal"])
    roughmap=nodes.new("ShaderNodeMapRange")
    roughmap.inputs["To Min"].default_value=max(.05,rough-.12)
    roughmap.inputs["To Max"].default_value=min(1,rough+.12)
    if family=="stone":
        pores=nodes.new("ShaderNodeTexVoronoi")
        pores.inputs["Scale"].default_value=scale*2
        links.new(mapping.outputs["Vector"],pores.inputs["Vector"])
        links.new(pores.outputs["Distance"],roughmap.inputs["Value"])
    else:
        links.new(micro.outputs["Fac"],roughmap.inputs["Value"])
    links.new(roughmap.outputs["Result"],bs.inputs["Roughness"])
    # Material-specific surface structure, retained in the baked PBR channels.
    if family in ("stone","roof"):
        brick=nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value=1
        brick.inputs["Brick Width"].default_value=.28 if family=="roof" else .5
        brick.inputs["Row Height"].default_value=.18 if family=="roof" else .25
        brick.inputs["Mortar Size"].default_value=.009
        brick.inputs["Mortar Smooth"].default_value=.006
        brick.inputs["Color1"].default_value=light
        brick.inputs["Color2"].default_value=dark
        brick.inputs["Mortar"].default_value=(.035,.045,.065,1) if family=="roof" else (.16,.15,.13,1)
        links.new(coord.outputs["UV"],brick.inputs["Vector"])
        mix=nodes.new("ShaderNodeMixRGB");mix.blend_type="MULTIPLY";mix.inputs[0].default_value=.18 if family=="roof" else .16
        links.new(brick.outputs["Color"],mix.inputs[1]);links.new(ramp.outputs["Color"],mix.inputs[2])
        links.new(mix.outputs[0],bs.inputs["Base Color"])
        links.new(brick.outputs["Fac"],bn.inputs["Height"])
        bn.inputs["Strength"].default_value=.32
        bn.invert=True
    elif family in ("fabric","brocade","wood"):
        wave=nodes.new("ShaderNodeTexWave");wave.wave_type="BANDS"
        wave.bands_direction="X";wave.inputs["Scale"].default_value=5.5 if family=="wood" else 42
        wave.inputs["Distortion"].default_value=5 if family=="wood" else .3
        links.new(coord.outputs["UV"],wave.inputs["Vector"])
        mix=nodes.new("ShaderNodeMixRGB");mix.blend_type="MULTIPLY";mix.inputs[0].default_value=.12 if family=="wood" else .18
        links.new(ramp.outputs["Color"],mix.inputs[1]);links.new(wave.outputs["Color"],mix.inputs[2])
        links.new(mix.outputs[0],bs.inputs["Base Color"])
        links.new(wave.outputs["Fac"],fine.inputs["Height"])

    for ob in bpy.context.scene.objects:
        if ob.type!="MESH" or not ob.name.startswith(family+"_") or ob.data.materials:continue
        ob.data.materials.append(mat)
        ob["surface_family"]=family
        ob["surface_requires_bake"]=True
# Shared bounded edge refinement for close-view architectural and furniture assets.
# Keep walkable and moving collision geometry unchanged.
for ob in list(bpy.context.scene.objects):
    if ob.type!="MESH" or ob.get("interactive_door") or ob.get("lift_safety_gate"):continue
    if not ob.name.startswith(("wood_table_top","wood_table_leg","wood_bookcase_side","wood_bookcase_cornice","wood_throne","stone_facade_capital","stone_facade_base","stone_column_base","stone_column_capital","stone_fireplace_mantel","metal_chest_strap","metal_gallery_frame","metal_gallery_frame_rosette","metal_gallery_heraldic_shield","brocade_gallery_heraldry")):continue
    if len(ob.data.vertices)>128:continue
    mod=ob.modifiers.new("close_view_edge_refinement","BEVEL")
    mod.width=.008 if ob.name.startswith("brocade_gallery_") else (.018 if ob.name.startswith("wood_") else (.012 if "gallery" in ob.name else .025))
    mod.segments=3
    mod.limit_method="ANGLE"
    mod.angle_limit=.6
    mod.use_clamp_overlap=True
    ob["edge_refinement"]=True
    normal=ob.modifiers.new("weighted_surface_normals","WEIGHTED_NORMAL")
    normal.keep_sharp=True
    normal.weight=50
# Associate independently authored vegetation and fountain parts with a physical assembly.
tree_trunks=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("wood_tree_trunk")]
fountain_bases=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("stone_fountain_base")]
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if ob.name.startswith(("wood_tree_trunk","wood_tree_branch","foliage_garden_tree","foliage_garden_crown","foliage_garden_leaf_cluster","foliage_courtyard_tree","foliage_courtyard_crown")):
        anchors=[a for a in tree_trunks if a.parent==ob.parent and math.hypot(a.location.x-ob.location.x,a.location.y-ob.location.y)<1.3]
        if anchors:
            a=min(anchors,key=lambda t:math.hypot(t.location.x-ob.location.x,t.location.y-ob.location.y))
            ob["support_assembly"]="tree:"+a.name
    if ob.name.startswith(("stone_fountain_base","stone_fountain_column","stone_fountain_bowl","stone_fountain_rim","water_fountain_surface")):
        anchors=[a for a in fountain_bases if a.parent==ob.parent and math.hypot(a.location.x-ob.location.x,a.location.y-ob.location.y)<2]
        if anchors:
            a=min(anchors,key=lambda t:math.hypot(t.location.x-ob.location.x,t.location.y-ob.location.y))
            ob["support_assembly"]="fountain:"+a.name
# Explicit material lifecycle metadata for castle meshes.
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    mat=ob.name.split("_")[0]
    ob["damageable"]=True;ob["damage_hp"]={"stone":300,"metal":250,"wood":100,"fabric":30,"brocade":35,"foliage":15,"grass":10,"ceramic":20,"glass":15,"paper":12,"wax":12}.get(mat,100)
    ob["combustible"]=mat in ("wood","fabric","wax","paper","brocade","foliage","grass")
    ob["collision_shape"]="mesh"
    if ob.get("interactive_door"):ob["dynamicCollision"]=True
    if any(k in ob.name for k in ("guard","baluster","handrail","atrium_rail","merlon")):
        ob["break_removes_collision"]=True;ob["fall_hazard"]=True;ob["damage_hp"]=80
        ob["guard_section"]=ob.get("guard_section",ob.name)
    ob["lifecycle_states"]="intact,aged,damaged,destroyed"+(",burning,charred" if ob["combustible"] else "")

# Remove only nonstructural wooden pieces intersecting the entrance opening.
# Retain the stone lintel, columns and iron gate assemblies.
for ob in list(groups[0].children):
    if ob.type=="MESH" and ob.name.startswith("wood_"):
        p=ob.location
        if abs(p.x-W/2)<2.4 and abs(p.y-.25)<.85 and 0<=p.z<4.05:
            bpy.data.objects.remove(ob,do_unlink=True)
# Assign deterministic damage groups and audit stair dimensions.
import hashlib
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if ob.name.startswith(("stone_outer_wall","stone_north_wall","stone_south_wall")):
        ob["damage_group"]=ob.name
        ob["ruin_candidate"]=int(hashlib.sha256(ob.name.encode()).hexdigest()[:8],16)%5==0
    if ob.get("guard_section"):
        ob["ruin_candidate"]=int(hashlib.sha256(str(ob["guard_section"]).encode()).hexdigest()[:8],16)%7==0
room_inventory=[]
for f in s["floors"]:
    z=f["z"];g=groups[z]
    for room in f["rooms"]:
        x,y,w,d=room["rect"];role=room["id"];counts={}
        for ob in g.children:
            if ob.type!="MESH":continue
            p=ob.location
            if not (x<=p.x<=x+w and y<=p.y<=y+d):continue
            name=ob.name.split(".")[0]
            counts[name]=counts.get(name,0)+1
        room_inventory.append({"floor":z,"room":role,"rect":room["rect"],"object_counts":counts,"omitted":[v for v in placement_omissions if v["floor"]==z and v["room"]==role]})
stair_audit=[]
for t in s["stairs"]:
    rise=t["to"]-t["from"];n=math.ceil(rise/.17);run=t["rect"][3]-3
    stair_audit.append({"from":t["from"],"to":t["to"],"riser":rise/n,"tread":run/n,"width":3,"landing":1.5,"dimension_pass":rise/n<=.18 and run/n>=.25})
out.mkdir(parents=True,exist_ok=True)
# Audit actual authored roof area and mandatory displays, independent of navigation scope.
rx=sorted({0,W,*[v for x,y,w,d in roof_holes for v in (x,x+w)]});ry=sorted({0,D,*[v for x,y,w,d in roof_holes for v in (y,y+d)]})
expected_area=sum((b-a)*(e-c) for a,b in zip(rx,rx[1:]) for c,e in zip(ry,ry[1:]) if not any(x<(a+b)/2<x+w and y<(c+e)/2<y+d for x,y,w,d in roof_holes))
actual_area=sum((b-a)*(e-c) for ob,(a,c,b,e) in roof_slabs if ob.name in bpy.context.scene.objects)
expected_training=3*sum(r["id"] in ("guard","armory","training") for f in s["floors"] for r in f["rooms"])
actual_training=sum(ob.get("castle_required_asset")=="training_shield" for ob in required_displays if ob.name in bpy.context.scene.objects)
spire_count=sum(ob.get("castle_required_asset")=="textured_spire" and ob.data.materials and ob.data.materials[0].name=="castle_surface_roof" for ob in required_displays if ob.name in bpy.context.scene.objects)
required=[ob.name for ob,_ in roof_slabs]+[ob.name for ob in required_displays]
asset_audit={"roof_area_expected":expected_area,"roof_area_actual":actual_area,"roof_holes":roof_holes,"training_shields_expected":expected_training,"training_shields_actual":actual_training,"textured_spires":spire_count,"required_meshes":required,"pass":abs(actual_area-expected_area)<.001 and expected_area>0 and actual_training==expected_training and spire_count==4}
(out/"castle-required-assets.json").write_text(json.dumps(asset_audit,indent=2))
if not asset_audit["pass"]:raise RuntimeError("Castle required roof or shield geometry missing")
(out/"furniture-placement-audit.json").write_text(json.dumps({"unresolved":[o.name for o in bpy.context.scene.objects if o.get("placement_unresolved")],"assembly_count":len({o.get("furniture_assembly") for o in bpy.context.scene.objects if o.get("furniture_assembly")}),"omitted":placement_omissions},indent=2))
(out/"stair-audit.json").write_text(json.dumps(stair_audit,indent=2))
(out/"room-object-inventory.json").write_text(json.dumps(room_inventory,indent=2))
bpy.context.view_layer.update()
issues=[]
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    if not all(math.isfinite(v) for v in ob.dimensions) or min(ob.dimensions)<=0:
        issues.append({"object":ob.name,"issue":"invalid dimensions"})
    if ob.get("break_removes_collision") and not ob.get("guard_section"):
        issues.append({"object":ob.name,"issue":"missing guard section"})
# Check fixture hierarchy and exported light ownership before saving.
fixture_rows=[]
for fixture in bpy.context.scene.objects:
    if fixture.type!="EMPTY" or not fixture.name.startswith(("castle_lantern_fixture","chandelier_fixture")):continue
    lights=[o for o in fixture.children if o.type=="LIGHT"]
    meshes=[o for o in fixture.children if o.type=="MESH"]
    valid=bool(lights and meshes) and all(o.get("fixture_group")==fixture.name for o in lights+meshes)
    fixture_rows.append({"fixture":fixture.name,"lights":len(lights),"meshes":len(meshes),"pass":valid})
    if not valid:issues.append({"object":fixture.name,"issue":"incomplete fixture ownership"})
(out/"fixture-audit.json").write_text(json.dumps(fixture_rows,indent=2))
(out/"geometry-audit.json").write_text(json.dumps({"issues":issues,"mesh_count":sum(o.type=="MESH" for o in bpy.context.scene.objects),"guard_count":sum(bool(o.get("break_removes_collision")) for o in bpy.context.scene.objects),"navigation_validated":False},indent=2))
if issues:raise ValueError(issues)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"castle_design-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"castle_design-review.glb").resolve()),export_format="GLB",export_extras=True,export_lights=True)
(out/"audit.json").write_text(json.dumps({"status":"review_only","layout_errors":errors,"limitations":["structural prototype","tower access and room navigation not validated","navigation and detailed furniture not validated"]}))
