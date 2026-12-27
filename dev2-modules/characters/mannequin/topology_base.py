"""Connected humanoid topology candidate (Blender 3.6+).
Unlike the previous disconnected ellipsoids, this begins with one connected
branching edge graph and creates a single continuous quad-dominant skin surface.
Engineering base mesh only; facial and finger topology are still incomplete.
"""
import bpy,sys,os,json,math
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from body_parameters import profile

def graph(profile_data):
    h=profile_data["height_scale"];w=profile_data["soft_tissue_scale"]
    sh=.30*profile_data["shoulder_scale"];hip=.19*profile_data["hip_scale"]
    nodes={"pelvis":((0,0,1.02*h),(.16*w,.13*w)),
           "waist":((0,0,1.20*h),(.17*w,.13*w)),
           "chest":((0,0,1.42*h),(.23*w,.16*w)),
           "neck":((0,0,1.61*h),(.075*w,.075*w)),
           "head":((0,0,1.76*h),(.125*w,.115*w)),
           "crown":((0,0,1.85*h),(.065*w,.065*w))}
    edges=[("pelvis","waist"),("waist","chest"),("chest","neck"),("neck","head"),("head","crown")]
    for side,sgn in (("L",1),("R",-1)):
        entries=[
            ("clavicle",((sgn*.15,0,1.52*h),(.10*w,.10*w)),"chest"),
            ("shoulder",((sgn*sh,0,1.48*h),(.105*w,.105*w)),"clavicle"),
            ("elbow",((sgn*(sh+.22),0,1.25*h),(.070*w,.070*w)),"shoulder"),
            ("wrist",((sgn*(sh+.41),0,1.03*h),(.045*w,.045*w)),"elbow"),
            ("palm",((sgn*(sh+.46),0,.97*h),(.060*w,.035*w)),"wrist"),
            ("hip",((sgn*hip,0,1.00*h),(.12*w,.12*w)),"pelvis"),
            ("knee",((sgn*hip,0,.57*h),(.085*w,.085*w)),"hip"),
            ("ankle",((sgn*hip,0,.13*h),(.055*w,.055*w)),"knee"),
            ("heel",((sgn*hip,-.08,.085*h),(.075*w,.08*w)),"ankle"),
            ("toe",((sgn*hip,-.23,.075*h),(.075*w,.075*w)),"heel")]
        for label,datum,parent in entries:
            name=label+"."+side;nodes[name]=datum
            edges.append((parent if parent in ("chest","pelvis") else parent+"."+side,name))
    return nodes,edges

def validate_graph(nodes,edges):
    if not nodes or not edges:raise ValueError("empty graph")
    adjacency={n:set() for n in nodes}
    for a,b in edges:
        if a not in nodes or b not in nodes or a==b:raise ValueError("bad graph edge")
        adjacency[a].add(b);adjacency[b].add(a)
    seen=set();pending=[next(iter(nodes))]
    while pending:
        node=pending.pop()
        if node in seen:continue
        seen.add(node);pending.extend(adjacency[node]-seen)
    if len(seen)!=len(nodes):raise ValueError("disconnected body graph")
    if len(edges)!=len(nodes)-1:raise ValueError("body graph must be a tree")
    return {"nodes":len(nodes),"edges":len(edges),"components":1}

def build(out,sex="female",lod=0):
    p=profile(sex)
    nodes,edges=graph(p)
    graph_report=validate_graph(nodes,edges)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    names=list(nodes);index={n:i for i,n in enumerate(names)}
    mesh=bpy.data.meshes.new("HumanoidQuadGraph")
    mesh.from_pydata([nodes[n][0] for n in names],[(index[a],index[b]) for a,b in edges],[])
    mesh.update()
    obj=bpy.data.objects.new("CanonicalConnectedBody",mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    skin=obj.modifiers.new("ConnectedBranchingSkin","SKIN")
    bpy.context.view_layer.update()
    layer=mesh.skin_vertices[0].data
    for i,n in enumerate(names):
        layer[i].radius=nodes[n][1]
        if n=="pelvis":layer[i].use_root=True
    bpy.ops.object.modifier_apply(modifier=skin.name)
    if lod==0:
        sub=obj.modifiers.new("QuadSubdivision","SUBSURF");sub.levels=1
        bpy.ops.object.modifier_apply(modifier=sub.name)
    for face in obj.data.polygons:face.use_smooth=True
    # Surface connectedness is checked after Skin evaluation, not just graph.
    adj={v.index:set() for v in obj.data.vertices}
    for e in obj.data.edges:
        a,b=e.vertices;adj[a].add(b);adj[b].add(a)
    pending=[0];seen=set()
    while pending:
        n=pending.pop()
        if n in seen:continue
        seen.add(n);pending.extend(adj[n]-seen)
    if len(seen)!=len(adj):raise ValueError("skin surface has disconnected components")
    boundary=sum(1 for e in obj.data.edges if len([p for p in obj.data.polygons if e.vertices[0] in p.vertices and e.vertices[1] in p.vertices])!=2)
    os.makedirs(out,exist_ok=True)
    material=bpy.data.materials.new("NeutralTopologyMaterial");material.diffuse_color=(.66,.58,.52,1)
    obj.data.materials.append(material)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out,"canonical_connected_"+sex+".glb"),export_format="GLB",use_selection=True)
    scene=bpy.context.scene;scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version[0]<5 else "BLENDER_EEVEE"
    scene.render.resolution_x=640;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.render.film_transparent=True;scene.render.image_settings.file_format="PNG"
    for label,position in (("front",(0,-4,1.1)),("side",(4,0,1.1)),("back",(0,4,1.1))):
        camdata=bpy.data.cameras.new(label);cam=bpy.data.objects.new(label,camdata);scene.collection.objects.link(cam)
        cam.location=position;cam.rotation_euler=(Vector((0,0,.98))-cam.location).to_track_quat("-Z","Y").to_euler()
        camdata.type="ORTHO";camdata.ortho_scale=2.25;scene.camera=cam
        lightdata=bpy.data.lights.new("key","AREA");light=bpy.data.objects.new("key",lightdata);scene.collection.objects.link(light)
        light.location=(-2,-3,4);lightdata.energy=1200;lightdata.size=4
        light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=os.path.join(out,"topology_"+sex+"_"+label+".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam,do_unlink=True);bpy.data.objects.remove(light,do_unlink=True)
    report={**graph_report,"surface_vertices":len(obj.data.vertices),"surface_faces":len(obj.data.polygons),
            "surface_connected":True,"boundary_edges":boundary,"rigged":False,"approved":False}
    with open(os.path.join(out,"topology_report.json"),"w") as f:json.dump(report,f,indent=2)
    print("TOPOLOGY_CANDIDATE",report)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    build(a[a.index("--out")+1] if "--out" in a else "/tmp/dev2-topology")
