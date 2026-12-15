"""Build regional candidate GLBs from the shared site layout and the published object master.
This produces candidates only; it does not alter the public master or deploy.
"""
import bpy, json, math, sys
from pathlib import Path
layout_path,site_root,out=map(Path,sys.argv[sys.argv.index("--")+1:])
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
def build_town(s):
    w,d=s["size"];
    lawn=registered_surface("tile-grass",ground)
    paving=registered_surface("tile-straight",road)
    box("ground_town",0,0,-.2,w,d,.4,lawn)
    box("ground_main_road",0,0,.015,12,d,.03,paving)
    for z in (-d*.27,0,d*.27):box("ground_cross_road",0,z,.025,w,6,.03,paving)
    box("ground_market_square",0,0,.04,20,20,.04,stone)
    templates={}
    for p in s["buildings"]:
        if p["assetId"] not in templates:templates[p["assetId"]]=load_template(p["assetId"])
        instance_template(templates[p["assetId"]],p)
    if s["type"]=="capital":
        # A distinct central civic keep, open toward the main plaza.
        for x in (-5.5,5.5):box("stone_wall_keep",x,d/2-7,3.2,1.0,12,6.4,stone)
        box("stone_wall_keep_rear",0,d/2-1.5,3.2,12,1,6.4,stone)
        for x in (-4.0,4.0):box("stone_wall_keep_front",x,d/2-12.5,3.2,3.5,1,6.4,stone)
        box("stone_door_lintel",0,d/2-12.5,5,4.5,1,2.8,stone)
        box("roof_slab_keep",0,d/2-7,6.65,12.8,13,.5,stone)
        box("floor_keep",0,d/2-7,.08,10.5,11,.12,stone)
    # The completed Celestia candidate supplies the same registered buildings,
    # market crossroad and courtyard grammar; regional plots add reusable props.
    for n,asset in enumerate(s.get("props",[])):
        if asset not in templates:templates[asset]=load_template(asset)
        for sign in (-1,1):
            x=sign*(8.5+n*1.6)
            y=sign*(d/2-4.5)
            instance_template(templates[asset],{"assetId":asset,"x":x,"z":y,"yaw":sign*math.pi/2})
    for root,items,mid in templates.values():
        for o in reversed(items):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(root,do_unlink=True)
def build_dungeon(s):
    w,d=s["size"];floors=s["floors"];height=4.8;descending=s["type"]!="tower"
    wall_material=registered_surface("tile-cliff",stone)
    # Retain the authored room graph and stair geometry; use the registered rock surface.
    for f in floors:
        level=f["level"];z=(-level if descending else level)*height
        box("floor_level_"+str(level),w/2,d/2,z-.2,w,d,.4,stone)
        links={frozenset(e) for e in f["links"]}
        rooms=f["rooms"]
        for r in rooms:
            x,y,rw,rd=r["rect"];ident=r["id"];x1=x+rw;y1=y+rd
            marker=box("room_floor_"+str(level)+"_"+ident,x+rw/2,y+rd/2,z+.015,rw,rd,.03,stone,r["name"])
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
                for yy in (y+.55,y1-.55):box("stone_column",xx,yy,z+1.9,.55,.55,3.8,wall_material)
        # External stair landing connects the first room on each storey.
        cy=rooms[0]["rect"][1]+rooms[0]["rect"][3]/2
        box("floor_stair_landing",-2,cy,z-.18,4,3.8,.36,stone)
    for i in range(len(floors)-1):
        za=(-i if descending else i)*height;zb=(-(i+1) if descending else i+1)*height
        low=min(za,zb);cy=floors[i]["rooms"][0]["rect"][1]+floors[i]["rooms"][0]["rect"][3]/2
        n=math.ceil(height/.18);tread=.30;lane=-5.8-i*3.2
        # Independent flights retained for subsequent navigation acceptance.
        for j in range(n):
            rise=height*(j+1)/n
            box("stair_step_"+str(i)+"_"+str(j),lane,cy+(j+.5)*tread,low+rise-.09,2.6,tread,.18,stone)
        box("floor_stair_lower_"+str(i),(lane-2)/2,cy,low-.18,abs(lane+2)+2.6,3.2,.36,stone)
        box("floor_stair_upper_"+str(i),(lane-2)/2,cy+n*tread,max(za,zb)-.18,abs(lane+2)+2.6,3.2,.36,stone)
        box("floor_stair_return_"+str(i),-2,cy+n*tread/2,max(za,zb)-.18,3.8,n*tread+.8,.36,stone)
    top=max(((-f["level"] if descending else f["level"])*height for f in floors))+height
    box("roof_slab",w/2,d/2,top-.2,w,d,.4,stone)
audit=[]
for site in layout:
    reset()
    theme=site.get("theme","silver")
    palette={"silver":(.42,.39,.33),"frost":(.49,.52,.57),"iron":(.44,.28,.22),"wind":(.46,.42,.31),"sanctuary":(.62,.59,.50),"gold":(.52,.39,.25),"coast":(.42,.46,.43)}
    color=palette.get(theme,palette["silver"]);stone.diffuse_color=(*color,1);stone.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*color,1)
    if site["type"] in ("town","capital"):build_town(site)
    else:build_dungeon(site)
    p=export(site["id"])
    audit.append({"id":site["id"],"name":site["name"],"size":site["size"],"floors":len(site.get("floors",[])),"rooms":sum(len(f["rooms"]) for f in site.get("floors",[])),"buildings":len(site.get("buildings",[])),"file":p.name,"bytes":p.stat().st_size,"status":"candidate_geometry_navigation_not_verified"})
(out/"regional-candidate-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
