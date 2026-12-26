"""Blender headless scan preview, preserving imported geometry and materials."""
import bpy, sys, json, bmesh, struct
from pathlib import Path
from mathutils import Vector
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("source",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument("--mode",choices=("all","overall","parts"),default="all")
parser.add_argument("--shard-index",type=int,default=0)
parser.add_argument("--shard-count",type=int,default=1)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
if not 0<=args.shard_index<args.shard_count: parser.error("invalid shard")
if args.mode=="all" and args.shard_count!=1: parser.error("sharding requires parts mode")
src,out=args.source,args.output
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
models=list(src.glob("*.gltf"))
if len(models)!=1: raise RuntimeError("EXPECTED_ONE_GLTF")
bpy.ops.import_scene.gltf(filepath=str(models[0]))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes: raise RuntimeError("NO_IMPORTED_MESH")
# Inventory source parts independently before any candidate simplification.
parts=[]
for o in meshes:
    corners=[o.matrix_world @ Vector(c) for c in o.bound_box]
    parts.append({"name":o.name,"parent":o.parent.name if o.parent else None,
                  "boundsMin":[min(p[i] for p in corners) for i in range(3)],
                  "boundsMax":[max(p[i] for p in corners) for i in range(3)],
                  "materials":[m.name for m in o.data.materials if m]})
(out/"source-parts.json").write_text(json.dumps({"parts":parts,"approved":False,"placementAllowed":False,"individualSeparationVerified":False},indent=2))
# Export named source mesh parts as isolated research candidates, not approved assets.
if args.mode!="overall" and models[0].stem in {"modular_fort_01","grass_medium_01","grass_medium_02","dandelion_01","celandine_01","flower_gazania"}:
    part_dir=out/"individual-candidates";part_dir.mkdir(exist_ok=True)
    part_stats=[]
    for index,o in enumerate(meshes):
        if index % args.shard_count != args.shard_index: continue
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.gltf(filepath=str(part_dir/("part-%03d.glb"%index)),export_format="GLB",use_selection=True)
        # Independent part LODs, preserving the source and its transform.
        for level,budget in enumerate((12000,4000,1500)):
            dup=o.copy();dup.data=o.data.copy();bpy.context.scene.collection.objects.link(dup)
            dup.data.calc_loop_triangles()
            bpy.ops.object.select_all(action="DESELECT");dup.select_set(True)
            bpy.context.view_layer.objects.active=dup
            mod=dup.modifiers.new("Part LOD","DECIMATE")
            mod.ratio=min(1.0,budget/max(1,len(dup.data.loop_triangles)))
            bpy.ops.object.modifier_apply(modifier=mod.name)
            target=part_dir/("part-%03d-lod%d.glb"%(index,level))
            bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",use_selection=True)
            with target.open("rb") as stream:
                magic,version,length=struct.unpack("<4sII",stream.read(12))
                chunk,kind=struct.unpack("<I4s",stream.read(8))
                if magic!=b"glTF" or version!=2 or kind!=b"JSON" or length!=target.stat().st_size: raise RuntimeError("INVALID_PART_GLB")
                doc=json.loads(stream.read(chunk))
            count=sum(doc["accessors"][p.get("indices",p["attributes"]["POSITION"])]["count"]//3 for node in doc.get("nodes",[]) if "mesh" in node for p in doc["meshes"][node["mesh"]]["primitives"] if p.get("mode",4)==4)
            part_stats.append({"part":index,"level":level,"triangles":count,"budget":budget,"budgetPassed":0<count<=budget,"bytes":target.stat().st_size})
            bpy.data.objects.remove(dup,do_unlink=True)
    (part_dir/"lod-metrics.json").write_text(json.dumps({"approved":False,"placementAllowed":False,"lods":part_stats},indent=2))
    bpy.ops.object.select_all(action="DESELECT")
points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)/2
size=max(hi-lo)
if size<=0: raise RuntimeError("INVALID_BOUNDS")
scene=bpy.context.scene
scene.world=bpy.data.worlds.new("Preview world")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.6,0.6,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.65
bpy.ops.object.light_add(type="AREA",location=center+Vector((2,-3,4))*size)
light=bpy.context.object
light.data.energy=700*size**2
light.data.shape="DISK";light.data.size=3*size
light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=32
scene.render.resolution_x=960;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
# Render each named mesh in isolation, using its own bounds.
if args.mode!="overall" and (out/"individual-candidates").is_dir():
    scene.cycles.samples=8
    scene.render.resolution_percentage=50
    print("INDIVIDUAL_SCREENING",len(meshes),"meshes",flush=True)
    for index,o in enumerate(meshes):
        if index % args.shard_count != args.shard_index: continue
        print("INDIVIDUAL_SCREENING_PART",index+1,len(meshes),flush=True)
        corners=[o.matrix_world @ Vector(c) for c in o.bound_box]
        low=Vector(tuple(min(p[i] for p in corners) for i in range(3)))
        high=Vector(tuple(max(p[i] for p in corners) for i in range(3)))
        part_center=(low+high)/2
        part_size=max(high-low)
        if part_size<=0: continue
        for other in meshes:other.hide_render=other!=o
        light.location=part_center+Vector((2,-3,4))*part_size
        light.data.energy=700*part_size**2
        light.data.size=3*part_size
        light.rotation_euler=(part_center-light.location).to_track_quat("-Z","Y").to_euler()
        bpy.ops.mesh.primitive_plane_add(size=part_size*4,location=(part_center.x,part_center.y,low.z+part_size*0.005))
        part_ground=bpy.context.object
        part_ground_mat=bpy.data.materials.new("Individual diagnostic ground")
        part_ground_mat.diffuse_color=(0.18,0.12,0.07,1)
        part_ground.data.materials.append(part_ground_mat)
        for view,direction in [("front",(1,-1,0.7)),("rear",(-1,1,0.7))]:
            cam.location=part_center+Vector(direction).normalized()*part_size*2.1
            cam.rotation_euler=(part_center-cam.location).to_track_quat("-Z","Y").to_euler()
            scene.render.filepath=str(out/"individual-candidates"/("part-%03d-%s.png"%(index,view)))
            bpy.ops.render.render(write_still=True)
        for level in range(3):
            candidate=out/"individual-candidates"/("part-%03d-lod%d.glb"%(index,level))
            if not candidate.exists(): continue
            before=set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(candidate))
            imported=[obj for obj in bpy.data.objects if obj not in before]
            o.hide_render=True
            for view,direction in [("front",(1,-1,0.7)),("rear",(-1,1,0.7))]:
                cam.location=part_center+Vector(direction).normalized()*part_size*2.1
                cam.rotation_euler=(part_center-cam.location).to_track_quat("-Z","Y").to_euler()
                scene.render.filepath=str(out/"individual-candidates"/("part-%03d-lod%d-%s.png"%(index,level,view)))
                bpy.ops.render.render(write_still=True)
            for obj in imported:bpy.data.objects.remove(obj,do_unlink=True)
            o.hide_render=False
        bpy.data.objects.remove(part_ground,do_unlink=True)
        bpy.data.materials.remove(part_ground_mat)
    scene.cycles.samples=32
    scene.render.resolution_percentage=100
    for o in meshes:o.hide_render=False
    light.location=center+Vector((2,-3,4))*size
    light.data.energy=700*size**2
    light.data.size=3*size
    light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()
if args.mode=="parts":
    (out/"shard-complete.json").write_text(json.dumps({"index":args.shard_index,"count":args.shard_count,"approved":False,"placementAllowed":False}))
    sys.exit(0)
for name,direction in [("near",(1,-1,0.7)),("mid",(-1,-1,0.8)),("far",(1,1,1.2))]:
    cam.location=center+Vector(direction).normalized()*size*({"near":2.1,"mid":2.8,"far":3.6}[name])
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
(out/"review.json").write_text(json.dumps({"approved":False,"placementAllowed":False,"meshCount":len(meshes),"source":"imported glTF","lodGenerated":False},indent=2))

# Research-only mobile LOD candidates. Preserve the imported source.
def triangles(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)
def exported_triangles(path):
    with path.open("rb") as stream:
        magic,version,length=struct.unpack("<4sII",stream.read(12))
        chunk,kind=struct.unpack("<I4s",stream.read(8))
        if magic!=b"glTF" or version!=2 or kind!=b"JSON" or length!=path.stat().st_size:
            raise RuntimeError("INVALID_GLB")
        doc=json.loads(stream.read(chunk))
    count=0
    for node in doc.get("nodes",[]):
        if "mesh" not in node: continue
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            if primitive.get("mode",4)!=4: raise RuntimeError("NON_TRIANGLE_PRIMITIVE")
            accessor=primitive.get("indices",primitive["attributes"]["POSITION"])
            count+=doc["accessors"][accessor]["count"]//3
    return count

stats=[]
mesh_diagnostics=[]
for level,budget in enumerate((12000,4000,1500)):
    # Downscale only the in-memory candidate textures; original source files stay intact.
    cap=(1024,512,256)[level]
    for image in bpy.data.images:
        if image.source not in {"FILE","GENERATED"} or not image.has_data: continue
        w,h=image.size
        if max(w,h)>cap:
            ratio=cap/max(w,h)
            image.scale(max(1,round(w*ratio)),max(1,round(h*ratio)))
            image.pack()
    copies=[]
    total=sum(triangles(o) for o in meshes)
    for o in meshes:
        dup=o.copy();dup.data=o.data.copy();scene.collection.objects.link(dup)
        copies.append(dup)
        bm=bmesh.new();bm.from_mesh(dup.data)
        before=len(bm.verts)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=max(size*1e-7,1e-9))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        mesh_diagnostics.append({'level':level,'mesh':o.name,'verticesBefore':before,'verticesAfter':len(bm.verts),'boundaryEdges':sum(e.is_boundary for e in bm.edges)})
        bm.to_mesh(dup.data);bm.free();dup.data.update()
        bpy.ops.object.select_all(action="DESELECT");dup.select_set(True)
        mod=dup.modifiers.new("Mobile LOD","DECIMATE")
        # Preserve UV and material boundaries where Blender supports delimiters.
        mod.ratio=min(1.0,budget/max(1,total))
        if models[0].stem.startswith(("fir_","island_tree","grass_","dandelion","celandine","flower_","fern_","didelta")):
            mod.use_collapse_triangulate=True
            # Weight vertices on small disconnected components to retain foliage.
            bm=bmesh.new();bm.from_mesh(dup.data);bm.verts.ensure_lookup_table()
            unseen=set(bm.verts)
            group=dup.vertex_groups.new(name="Foliage retention")
            while unseen:
                seed=unseen.pop();component=[seed];stack=[seed]
                while stack:
                    v=stack.pop()
                    for e in v.link_edges:
                        w=e.other_vert(v)
                        if w in unseen:
                            unseen.remove(w);stack.append(w);component.append(w)
                weight=0.15 if len(component)<=12 else 1.0
                group.add([v.index for v in component],weight,"REPLACE")
            bm.free()
            mod.vertex_group=group.name
            mod.vertex_group_factor=1.0
        bpy.context.view_layer.objects.active=dup
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in copies:o.select_set(True)
    target=out/("lod%d.glb"%level)
    bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",use_selection=True,export_image_format="AUTO",export_jpeg_quality=80)
    actual=exported_triangles(target)
    mesh_actual=sum(triangles(o) for o in copies)
    stats.append({"level":level,"faces":mesh_actual,"triangles":actual,"meshTriangles":mesh_actual,"budget":budget,"budgetPassed":actual<=budget,"bytes":target.stat().st_size})
    for o in meshes:o.hide_render=True
    for view,direction in [("near",(1,-1,0.7)),("rear",(-1,1,0.7))]:
        cam.location=center+Vector(direction).normalized()*size*2.1
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/("lod%d-%s.png"%(level,view)))
        bpy.ops.render.render(write_still=True)
    # Diagnostic ground only: never exported or registered as a game asset.
    bpy.ops.mesh.primitive_plane_add(size=size*5,location=(center.x,center.y,lo.z+size*0.025))
    ground=bpy.context.object
    mat=bpy.data.materials.new("Diagnostic neutral ground")
    mat.diffuse_color=(0.18,0.19,0.16,1)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    shader=nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=0.88
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=18
    noise.inputs["Detail"].default_value=4
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(0.065,0.045,0.025,1)
    ramp.color_ramp.elements[1].color=(0.22,0.19,0.10,1)
    links.new(noise.outputs["Fac"],ramp.inputs[0])
    links.new(ramp.outputs["Color"],shader.inputs["Base Color"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=0.25
    bump.inputs["Distance"].default_value=size*0.008
    links.new(noise.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    ground.data.materials.append(mat)
    for depth in (() if models[0].stem in {'rock_09','boulder_01','mountainside'} else (0.025,0.10,0.20)):
        ground.location.z=lo.z+size*depth
        for view,direction in [("contact-front",(1,-1,0.25)),("contact-rear",(-1,1,0.25))]:
            cam.location=center+Vector(direction).normalized()*size*2.5
            cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
            scene.render.filepath=str(out/("lod%d-%s-depth%03d.png"%(level,view,round(depth*1000))))
            bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ground,do_unlink=True)
    # Isolated continuous terrain test, not a registered map or production placement.
    import math
    asset=models[0].stem
    depth={"rock_09":0.05,"boulder_01":0.20,"mountainside":0.20}.get(asset,0.10)
    n=65
    verts=[]
    for iy in range(n):
        for ix in range(n):
            x=(ix/(n-1)-0.5)*size*5
            y=(iy/(n-1)-0.5)*size*5
            z=lo.z+size*depth+size*0.035*math.sin(x/size*3)*math.cos(y/size*3)
            if asset=="mountainside":
                z+=size*0.85*math.exp(-((x/size+0.15)**2+(y/size-0.65)**2)*1.2)
                z+=size*0.25*math.exp(-((x/size-0.65)**2+(y/size-0.15)**2)*3)
            verts.append((center.x+x,center.y+y,z))
    faces=[(y*n+x,y*n+x+1,(y+1)*n+x+1,(y+1)*n+x) for y in range(n-1) for x in range(n-1)]
    terrain_mesh=bpy.data.meshes.new("Diagnostic continuous terrain")
    terrain_mesh.from_pydata(verts,[],faces);terrain_mesh.update()
    terrain=bpy.data.objects.new("Diagnostic continuous terrain",terrain_mesh)
    scene.collection.objects.link(terrain)
    terrain.data.materials.append(mat)
    for poly in terrain.data.polygons:poly.use_smooth=True
    for view,direction in [("front",(1,-1,0.35)),("rear",(-1,1,0.35))]:
        cam.location=center+Vector(direction).normalized()*size*2.8
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/("lod%d-terrain-%s.png"%(level,view)))
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(terrain,do_unlink=True)
    bpy.data.meshes.remove(terrain_mesh)
    for o in meshes:o.hide_render=False
    for o in copies:bpy.data.objects.remove(o,do_unlink=True)
(out/"lod-metrics.json").write_text(json.dumps({"approved":False,"placementAllowed":False,"lods":stats,"meshDiagnostics":mesh_diagnostics},indent=2))

(out/"review.json").write_text(json.dumps({"approved":False,"placementAllowed":False,"meshCount":len(meshes),"source":"imported glTF","lodGenerated":len(stats)==3,"lodBudgetPassed":all(s["budgetPassed"] for s in stats),"visualReviewRequired":True,"devicePerformanceVerified":False},indent=2))
