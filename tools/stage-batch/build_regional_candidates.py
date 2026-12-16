"""Build regional candidate GLBs from the shared site layout and the published object master.
This produces candidates only; it does not alter the public master or deploy.
"""
import bpy, json, math, sys, hashlib, struct
from mathutils import Vector
from pathlib import Path
layout_path,site_root,out=map(Path,sys.argv[sys.argv.index("--")+1:sys.argv.index("--")+4])
layout=json.loads(layout_path.read_text()); out.mkdir(parents=True,exist_ok=True)
master=site_root/"stage-output/object-master.json";rows=json.loads(master.read_text())["models"]
by_id={x["id"]:x for x in rows if x.get("url")}
def reset():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    # Free prior site geometry and imported images; keep reusable generated materials.
    for mesh in list(bpy.data.meshes):
        if not mesh.users:bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if not mat.users and not mat.name.startswith("candidate_"):bpy.data.materials.remove(mat)
    for image in list(bpy.data.images):
        if not image.users:bpy.data.images.remove(image)
def material(name,color,rough=.9):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=rough
    return m
stone=material("candidate_stone",(.42,.39,.33));ground=material("candidate_ground",(.24,.34,.17));road=material("candidate_road",(.39,.32,.23));wood=material("candidate_wood",(.28,.16,.08))
def box(name,x,y,z,w,d,h,mat,role=None):
    if min(w,d,h)<=0:return
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.name=name;o.dimensions=(w,d,h);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
    # Meter-scaled planar UVs prevent a single stone pattern stretching over a hall.
    uv=o.data.uv_layers.active or o.data.uv_layers.new(name="UVMap")
    for poly in o.data.polygons:
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        a,b=[i for i in range(3) if i!=axis]
        for li in poly.loop_indices:
            co=o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[a]/2.0,co[b]/2.0)
    if role:o["room_role"]=role
    o["damageable"]=not name.startswith(("floor_","stair_","ground_"))
    return o
def export(id):
    p=out/(id+".glb")
    bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB",export_extras=True,export_animations=False)
    return p
def load_template(asset):
    def matches(row):
        return any(isinstance(v,str) and (v==asset or asset in v.split("?")[0].split("#")[0].split("/")) for v in (row.get("id"),row.get("name"),row.get("url"),row.get("glb")))
    def score(row):
        p=str(row.get("url") or row.get("glb") or "").split("?")[0]
        return 200*bool(row.get("shared_mapchip") and row.get("id")==asset)+100*p.endswith("/materials/material-review.glb")+10*(row.get("id")==asset)+5*bool(row.get("lod_variants"))
    candidates=sorted((row for row in rows if matches(row)),key=score,reverse=True)
    row=candidates[0] if candidates else None
    if row is None:raise RuntimeError("Unregistered regional asset "+asset)
    p=(master.parent/row["url"].split("?")[0]).resolve()
    if not p.is_relative_to(site_root.resolve()) or not p.is_file():raise RuntimeError("Missing registered asset "+asset)
    prior=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p));items=[o for o in bpy.data.objects if o not in prior]
    root=bpy.data.objects.new("template_"+asset,None);bpy.context.collection.objects.link(root)
    for o in items:
        if o.parent not in items:
            mat=o.matrix_world.copy();o.parent=root;o.matrix_world=mat
    bpy.context.view_layer.update()
    from mathutils import Vector
    pts=[o.matrix_world@Vector(c) for o in items if o.type=="MESH" for c in o.bound_box]
    if not pts:raise RuntimeError("Empty registered asset "+asset)
    mid=Vector(((min(p.x for p in pts)+max(p.x for p in pts))/2,(min(p.y for p in pts)+max(p.y for p in pts))/2,min(p.z for p in pts)))
    root.location=-mid;bpy.context.view_layer.update()
    return root,items,mid
def instance_template(data,p):
    original,items,mid=data
    root=bpy.data.objects.new("placement_"+p["assetId"],None);bpy.context.collection.objects.link(root)
    root.location=(p["x"],p["z"],p.get("height",0));root.rotation_euler.z=p.get("yaw",0);root["object_master_id"]=p["assetId"]
    # Preserve the source node hierarchy, mesh data and relative transforms.
    copies={}
    for o in items:
        c=o.copy();c.data=o.data;bpy.context.collection.objects.link(c);copies[o]=c
    for o,c in copies.items():
        if o.parent in copies:c.parent=copies[o.parent];c.matrix_parent_inverse=o.matrix_parent_inverse.copy();c.matrix_basis=o.matrix_basis.copy()
        else:c.parent=root;c.matrix_parent_inverse=o.matrix_parent_inverse.copy();c.matrix_basis=o.matrix_basis.copy();c.location-=mid
def registered_surface(asset, fallback):
    # Reuse the source PBR material rather than synthesizing a flat replacement.
    root,items,mid=load_template(asset)
    mats=[m for o in items if o.type=="MESH" for m in o.data.materials if m]
    def score(m):
        return sum(n.type=="TEX_IMAGE" and n.image is not None for n in m.node_tree.nodes) if m.use_nodes else 0
    best=max(mats,key=score,default=None)
    result=best.copy() if best and score(best)>0 else fallback
    if result is not fallback:result.name="regional_surface_"+asset
    for o in reversed(items):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
    return result
# Import the actual approved royal castle once, rather than inventing new flat
# materials and primitive columns for every site. Keep only the reused data.
def royal_reference():
    root,items,_=load_template("castle-grand-hall-v1")
    def source(prefix,texture=False):
        candidates=[o for o in items if o.type=="MESH" and o.name.startswith(prefix) and len(o.data.vertices)>0]
        if not candidates:raise RuntimeError("Royal castle component missing: "+prefix)
        def score(o):
            return sum(n.type=="TEX_IMAGE" and n.image is not None for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes)
        result=max(candidates,key=score)
        if texture and score(result)==0:raise RuntimeError("Untextured royal reference: "+prefix)
        return result
    def surface(prefix):
        o=source(prefix,True)
        candidates=[m for m in o.data.materials if m and m.use_nodes]
        m=max(candidates,key=lambda m:sum(n.type=="TEX_IMAGE" and n.image is not None for n in m.node_tree.nodes))
        m.use_fake_user=True
        return m
    def component(prefix):
        o=source(prefix);mesh=o.data
        mesh.use_fake_user=True
        for m in mesh.materials:
            if m:m.use_fake_user=True
        coords=[v.co for v in mesh.vertices]
        lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
        hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
        return mesh,lo,hi
    data={"floor":surface("stone_floor"),"wall":surface("stone_room_wall"),
          "column":component("stone_grand_column"),"base":component("stone_column_base"),
          "capital":component("stone_column_capital")}
    for o in reversed(items):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
    return data
royal=royal_reference()
def royal_part(key,name,x,y,z,w,d,h):
    mesh,lo,hi=royal[key]
    size=hi-lo
    if min(size)<=1e-5:raise RuntimeError("Invalid royal component "+key)
    scale=Vector((w/size.x,d/size.y,h/size.z))
    center=(hi+lo)/2
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
    o.scale=scale;o.location=Vector((x,y,z))-Vector(tuple(center[i]*scale[i] for i in range(3)))
    o["object_master_id"]="castle-grand-hall-v1";o["source_component"]=key
    o["damageable"]=False
    return o
def build_town(s):
    w,d=s["size"];
    lawn=registered_surface("tile-grass",ground)
    paving=registered_surface("tile-straight",road)
    box("ground_town",0,0,-.2,w,d,.4,lawn)
    box("ground_main_road",0,0,.015,12,d,.03,paving)
    for z in (-d*.27,0,d*.27):box("ground_cross_road",0,z,.025,w,6,.03,paving)
    box("ground_market_square",0,0,.04,20,20,.04,royal["floor"])
    # Reuse registered street paving for each approach rather than bare soil/grass.
    for p in s["buildings"]:
        x,z=p["x"],p["z"]
        direction=-1 if x>0 else 1
        box("ground_house_approach",x+direction*5.5,z,.035,5,3,.04,paving)
    templates={}
    for p in s["buildings"]:
        if p["assetId"] not in templates:templates[p["assetId"]]=load_template(p["assetId"])
        instance_template(templates[p["assetId"]],p)
    if s["type"]=="capital":
        # A distinct central civic keep, open toward the main plaza.
        for x in (-5.5,5.5):box("stone_wall_keep",x,d/2-7,3.2,1.0,12,6.4,royal["wall"])
        box("stone_wall_keep_rear",0,d/2-1.5,3.2,12,1,6.4,royal["wall"])
        for x in (-4.0,4.0):box("stone_wall_keep_front",x,d/2-12.5,3.2,3.5,1,6.4,royal["wall"])
        box("stone_door_lintel",0,d/2-12.5,5,4.5,1,2.8,royal["wall"])
        box("roof_slab_keep",0,d/2-7,6.65,12.8,13,.5,royal["floor"])
        box("floor_keep",0,d/2-7,.08,10.5,11,.12,royal["floor"])
    # The completed Celestia candidate supplies the same registered buildings,
    # market crossroad and courtyard grammar; regional plots add reusable props.
    for n,asset in enumerate(s.get("props",[])):
        if asset not in templates:templates[asset]=load_template(asset)
        for sign in (-1,1):
            x=sign*(8.5+n*1.6)
            y=sign*(d/2-4.5)
            instance_template(templates[asset],{"assetId":asset,"x":x,"z":y,"yaw":sign*math.pi/2})
    # Distinct civic streetscape; reuse textured masonry without blocking the main road.
    for sign in (-1,1):
        for yy in (-d*.44,d*.44):
            royal_part("base","street_marker_base",sign*7.5,yy,.15,.85,.85,.3)
            royal_part("column","street_marker_column",sign*7.5,yy,.85,.45,.45,1.4)
            royal_part("capital","street_marker_cap",sign*7.5,yy,1.65,.65,.65,.2)
    # Roadside planting and stone edging use existing materials and avoid plot entrances.
    for sign in (-1,1):
        for yy in (-d*.38,d*.38):
            box("ground_plaza_border",sign*7.2,yy,.10,.35,4,.20,royal["wall"])
            if "bush-review" in templates:
                instance_template(templates["bush-review"],{"assetId":"bush-review","x":sign*8.2,"z":yy,"yaw":0})
    for root,items,mid in templates.values():
        for o in reversed(items):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(root,do_unlink=True)
def build_dungeon(s):
    w,d=s["size"];floors=s["floors"];height=4.8;descending=s["type"]!="tower"
    wall_material=registered_surface("tile-cliff",royal["wall"]) if s["type"]=="cave" else royal["wall"]
    floor_material=royal["floor"]
    props={}
    def room_prop(asset,x,y,z):
        if asset not in props:props[asset]=load_template(asset)
        instance_template(props[asset],{"assetId":asset,"x":x,"z":y,"height":z,"yaw":0})
    # Retain the authored room graph and stair geometry; use the registered rock surface.
    for f in floors:
        level=f["level"];z=(-level if descending else level)*height
        box("floor_level_"+str(level),w/2,d/2,z-.2,w,d,.4,floor_material)
        links={frozenset(e) for e in f["links"]}
        rooms=f["rooms"]
        for r in rooms:
            x,y,rw,rd=r["rect"];ident=r["id"];x1=x+rw;y1=y+rd
            marker=box("room_floor_"+str(level)+"_"+ident,x+rw/2,y+rd/2,z+.015,rw,rd,.03,floor_material,r["name"])
            marker["room_width"]=rw;marker["room_depth"]=rd;marker["floor_elevation"]=z
            for side,axis,along,span in [("west","y",x,rd),("east","y",x1,rd),("south","x",y,rw),("north","x",y1,rw)]:
                other=None
                for q in rooms:
                    qx,qy,qw,qd=q["rect"]
                    if side=="west" and abs(qx+qw+4-x)<.01 and qy==y:other=q
                    if side=="east" and abs(x1+4-qx)<.01 and qy==y:other=q
                    if side=="south" and abs(qy+qd+4-y)<.01 and qx==x:other=q
                    if side=="north" and abs(y1+4-qy)<.01 and qx==x:other=q
                opening=(other is not None and frozenset((ident,other["id"])) in links) or (ident=="r0" and side=="west")
                start=y if axis=="y" else x;mid=start+span/2;segments=[(start,mid-1.25),(mid+1.25,start+span)] if opening else [(start,start+span)]
                for a,b in segments:
                    name="stone_wall_"+str(level)+"_"+ident+"_"+side
                    if axis=="y":box(name,along,(a+b)/2,z+1.9,.38,b-a,3.8,wall_material)
                    else:box(name,(a+b)/2,along,z+1.9,b-a,.38,3.8,wall_material)
                if opening:
                    if axis=="y":box("stone_door_lintel",along,mid,z+3.35,.48,2.5,.9,wall_material)
                    else:box("stone_door_lintel",mid,along,z+3.35,2.5,.48,.9,wall_material)
            for xx in (x+.55,x1-.55):
                for yy in (y+.55,y1-.55):
                    royal_part("column","stone_column_royal",xx,yy,z+1.9,.55,.55,3.8)
                    royal_part("base","stone_column_base_royal",xx,yy,z+.12,.72,.72,.24)
                    royal_part("capital","stone_column_capital_royal",xx,yy,z+3.68,.72,.72,.24)
            # Keep the room center and linked doorway axes clear. Put storage props
            # only in appropriate rooms, using the same master as the royal town.
            if any(k in r["name"] for k in ("保管","倉庫","採掘","詰所","記録")):
                room_prop("crate-review",x+2.4,y+2.4,z+.04)
                room_prop("barrel-review",x+4.0,y+2.4,z+.04)
            # Reuse existing textured masonry for room-specific furnishing bases.
            if rw>=12 and rd>=12:
                if any(k in r["name"] for k in ("祭壇","封印","守護")):
                    box("room_altar",x+2.6,y1-2.6,z+.55,1.8,.9,1.1,royal["wall"],r["name"])
                    box("room_altar_top",x+2.6,y1-2.6,z+1.16,2.0,1.1,.12,floor_material)
                elif any(k in r["name"] for k in ("監視","記録","詰所")):
                    box("room_workbench",x+2.6,y1-2.6,z+.8,1.8,.75,.16,wood,r["name"])
                    for dx in (-.65,.65):
                        box("room_workbench_leg",x+2.6+dx,y1-2.6,z+.36,.16,.65,.72,wood)
            # Reuse known registered props along room edges, away from doorway axes.
            if any(k in r["name"] for k in ("監視","守護","宝物","封印","祭壇")) and rw>=12 and rd>=12:
                room_prop("crate-review",x1-2.5,y+2.5,z+.04)
            if any(k in r["name"] for k in ("記録","詰所","保管")) and rw>=12 and rd>=12:
                room_prop("barrel-review",x1-2.5,y1-2.5,z+.04)
        # External stair landing connects the first room on each storey.
        cy=rooms[0]["rect"][1]+rooms[0]["rect"][3]/2
        box("floor_stair_landing",-2,cy,z-.18,4,3.8,.36,floor_material)
    for i in range(len(floors)-1):
        za=(-i if descending else i)*height;zb=(-(i+1) if descending else i+1)*height
        low=min(za,zb);cy=floors[i]["rooms"][0]["rect"][1]+floors[i]["rooms"][0]["rect"][3]/2
        n=math.ceil(height/.18);tread=.30;lane=-5.8-i*3.2
        # Independent flights retained for subsequent navigation acceptance.
        for j in range(n):
            rise=height*(j+1)/n
            box("stair_step_"+str(i)+"_"+str(j),lane,cy+(j+.5)*tread,low+rise-.09,2.6,tread,.18,floor_material)
        box("floor_stair_lower_"+str(i),(lane-2)/2,cy,low-.18,abs(lane+2)+2.6,3.2,.36,floor_material)
        box("floor_stair_upper_"+str(i),(lane-2)/2,cy+n*tread,max(za,zb)-.18,abs(lane+2)+2.6,3.2,.36,floor_material)
        box("floor_stair_return_"+str(i),-2,cy+n*tread/2,max(za,zb)-.18,3.8,n*tread+.8,.36,floor_material)
    top=max(((-f["level"] if descending else f["level"])*height for f in floors))+height
    box("roof_slab",w/2,d/2,top-.2,w,d,.4,floor_material)
    # Decorative fixtures remain outside the central doorway and stair axes.
    for f in floors:
        zz=(-f["level"] if descending else f["level"])*height
        for r in f["rooms"]:
            x,y,rw,rd=r["rect"]
            if rw<12 or rd<12:continue
            for xx in (x+2,x+rw-2):
                box("wall_lamp_bracket",xx,y+.28,zz+2.65,.18,.42,.18,wood)
                box("wall_lamp_body",xx,y+.48,zz+2.82,.24,.24,.32,wood)
    # Frame the surface entrance without narrowing the existing 2.5m doorway.
    if descending:
        cy=floors[0]["rooms"][0]["rect"][1]+floors[0]["rooms"][0]["rect"][3]/2
        for yy in (cy-2.1,cy+2.1):
            royal_part("column","entrance_column",-.55,yy,1.9,.65,.65,3.8)
            royal_part("base","entrance_base",-.55,yy,.15,.85,.85,.3)
            royal_part("capital","entrance_capital",-.55,yy,3.65,.85,.85,.3)
        box("entrance_cornice",-.55,cy,4.05,1.2,5.2,.45,wall_material)
    # Tower exterior: preserve the existing entry and external stair lanes.
    if s["type"]=="tower":
        for xx in (.35,w-.35):
            for yy in (.35,d-.35):
                box("tower_corner_buttress",xx,yy,top/2,1.1,1.1,top,wall_material)
        for yy in (.25,d-.25):
            box("tower_cornice",w/2,yy,top+.15,w,.65,.5,wall_material)
            for xx in range(1,int(w),3):
                box("tower_merlon",xx,yy,top+.85,1.3,.65,1.1,wall_material)
        for xx in (.25,w-.25):
            box("tower_cornice",xx,d/2,top+.15,.65,d,.5,wall_material)
            for yy in range(1,int(d),3):
                box("tower_merlon",xx,yy,top+.85,.65,1.3,1.1,wall_material)
    for root,items,_ in props.values():
        for o in reversed(items):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(root,do_unlink=True)
audit=[]
checkpoint=out/"regional-candidate-audit.json"
fingerprint=hashlib.sha256(layout_path.read_bytes()+master.read_bytes()+Path(__file__).read_bytes()).hexdigest()
previous={}
if "--resume-regional" in sys.argv and checkpoint.exists():
    previous={a["id"]:a for a in json.loads(checkpoint.read_text()) if a.get("fingerprint")==fingerprint}
def reusable(site):
    a=previous.get(site["id"])
    if not a:return None
    p=out/(site["id"]+".glb")
    try:
        with p.open("rb") as f:magic,version,size=struct.unpack("<4sII",f.read(12))
        if magic!=b"glTF" or version!=2 or size!=p.stat().st_size or size!=a["bytes"]:return None
        if "--save-regional-blend" in sys.argv and not (out/(site["id"]+".blend")).is_file():return None
        return a
    except (OSError,struct.error,KeyError):return None
for site in layout:
    cached=reusable(site)
    if cached:
        audit.append(cached)
        print("Resume: "+site["id"],flush=True)
        continue
    reset()
    theme=site.get("theme","silver")
    palette={"silver":(.42,.39,.33),"frost":(.49,.52,.57),"iron":(.44,.28,.22),"wind":(.46,.42,.31),"sanctuary":(.62,.59,.50),"gold":(.52,.39,.25),"coast":(.42,.46,.43)}
    color=palette.get(theme,palette["silver"]);stone.diffuse_color=(*color,1);stone.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*color,1)
    if site["type"] in ("town","capital"):build_town(site)
    else:build_dungeon(site)
    # Record geometry cost before export; never mark navigation or FPS as verified.
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    unique={o.data for o in meshes}
    for mesh in unique:mesh.calc_loop_triangles()
    triangles=sum(len(o.data.loop_triangles) for o in meshes)
    unique_triangles=sum(len(m.loop_triangles) for m in unique)
    # Geometry preflight: reject invalid transforms, empty meshes and nonfinite bounds.
    bpy.context.view_layer.update()
    for o in meshes:
        if not o.data.vertices or not o.data.polygons:
            raise RuntimeError(site["id"]+": empty mesh "+o.name)
        if not all(math.isfinite(v) for row in o.matrix_world for v in row):
            raise RuntimeError(site["id"]+": invalid transform "+o.name)
        if not all(math.isfinite(v) for corner in o.bound_box for v in corner):
            raise RuntimeError(site["id"]+": invalid bounds "+o.name)
        if not any(m is not None for m in o.data.materials):
            raise RuntimeError(site["id"]+": missing material "+o.name)
    p=export(site["id"])
    # Retain source for the shared LOD pipeline only when explicitly requested.
    if "--save-regional-blend" in sys.argv:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str((out/(site["id"]+".blend")).resolve()),copy=True)
    audit.append({"fingerprint":fingerprint,"id":site["id"],"name":site["name"],"size":site["size"],"floors":len(site.get("floors",[])),"rooms":sum(len(f["rooms"]) for f in site.get("floors",[])),"buildings":len(site.get("buildings",[])),"file":p.name,"bytes":p.stat().st_size,"reference":"castle-grand-hall-v1","reference_components":["floor","wall","column","base","capital"],"mesh_instances":len(meshes),"unique_meshes":len(unique),"triangles":triangles,"unique_triangles":unique_triangles,"status":"candidate_geometry_navigation_not_verified"})
    checkpoint=out/"regional-candidate-audit.json"
    temporary=checkpoint.with_suffix(".tmp")
    temporary.write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    temporary.replace(checkpoint)
(out/"regional-candidate-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
