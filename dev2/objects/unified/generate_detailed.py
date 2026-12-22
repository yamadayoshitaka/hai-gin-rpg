"""Structured four-domain candidate generator. Blender Z-up, metres, no master writes."""
import bpy, json, math, sys, hashlib, re, struct
from pathlib import Path
from mathutils import Vector
from math import radians
request, output = map(Path, sys.argv[sys.argv.index("--")+1:])
q=json.loads(request.read_text())
out=output.resolve()
if out.exists(): raise FileExistsError(out)
domain=q["domain"]
assert domain in {"object","building","map_tile","person"}
assert re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}",q["assetId"])
assert q["schemaVersion"]==1 and q["inferredFields"] and q["reviewRequired"] is True
module=Path(__file__).resolve().parent.parent
masters={x["id"]:x for x in json.loads((module/"materials.json").read_text())["items"]}
actions={x["id"] for x in json.loads((module/"action-master.json").read_text())["actions"]}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.render.fps=30
nodes={}; physical=[]; parts=[]; mats={}
def vec(v,n=3,positive=False):
    assert len(v)==n and all(isinstance(x,(int,float)) and math.isfinite(x) and (not positive or x>0) for x in v),v
    return Vector(v)
def material(mid):
    assert mid in masters,mid
    if mid not in mats:
        m=bpy.data.materials.new(mid); m.use_nodes=True
        p=masters[mid]["pbr"]; s=m.node_tree.nodes.get("Principled BSDF")
        s.inputs["Base Color"].default_value=p["baseColor"]; s.inputs["Roughness"].default_value=p["roughness"]; s.inputs["Metallic"].default_value=p["metallic"]
        if q.get("textureFiles",{}).get(mid):
            tex_path=Path(q["textureFiles"][mid]).resolve()
            img=bpy.data.images.load(str(tex_path),check_existing=True)
            tex=m.node_tree.nodes.new("ShaderNodeTexImage");tex.image=img
            m.node_tree.links.new(tex.outputs["Color"],s.inputs["Base Color"])
        mats[mid]=m
    return mats[mid]
def box(p):
    i=p["id"]; assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",i) and i not in nodes
    c=vec(p["centerM"]); size=vec(p["sizeM"],positive=True); pivot=vec(p.get("pivotM",p["centerM"]))
    shape=p.get("shape","box")
    assert shape in ("box","ellipsoid","gable")
    rotation=vec(p.get("rotationDeg",[0,0,0]))
    if shape=="ellipsoid":bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.5,location=c)
    elif shape=="gable":
        gm=bpy.data.meshes.new(p["id"]+"_gable")
        gm.from_pydata([(-.5,-.5,-.5),(.5,-.5,-.5),(0,-.5,.5),(-.5,.5,-.5),(.5,.5,-.5),(0,.5,.5)],[],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]);gm.update()
        ob=bpy.data.objects.new(p["id"]+"_mesh",gm);scene.collection.objects.link(ob);ob.location=c;bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    else:bpy.ops.mesh.primitive_cube_add(size=1,location=c)
    mesh=bpy.context.object; mesh.name=i+"_mesh"; mesh.scale=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mesh.data.materials.append(material(p["materialId"]))
    if p["materialId"] in q.get("textureFiles",{}) and not mesh.data.uv_layers:
        uv=mesh.data.uv_layers.new(name="UVMap")
        for f in mesh.data.polygons:
            for li in f.loop_indices:
                co=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
                uv.data[li].uv=(co.x+.5,co.z+.5)
    node=bpy.data.objects.new(i,None); scene.collection.objects.link(node); node.location=pivot
    mesh.parent=node; mesh.location=c-pivot; mesh.rotation_euler=tuple(map(radians,rotation))
    nodes[i]=node
    parent=p.get("parentId")
    if parent:
        assert parent in nodes, "parts must be topologically ordered"
        node.parent=nodes[parent]; node.location=pivot-nodes[parent].matrix_world.translation
    bpy.context.view_layer.update()
    density=masters[p["materialId"]]["physical"]["density"]
    physical.append({"partId":i,"shape":"box","centerM":list(c),"sizeM":list(size),"massKg":math.prod(size)*density,"densityKgM3":density,"motionType":p.get("motionType","static"),"colliderNode":i,"orientationDeg":list(rotation),"estimated":True})
    parts.append({"id":i,"parentId":parent,"materialId":p["materialId"],"pivotM":list(pivot),"shape":shape,"rotationDeg":list(rotation)})
    return mesh
def spec(i,c,s,m,**kw):return dict(id=i,centerM=c,sizeM=s,materialId=m,**kw)
if domain in ("object","building"):
    for p in q["parts"]:box(p)
    if domain=="building":
        assert q["building"]["floors"] and q["building"]["rooms"] and q["building"]["openings"]
        assert all(x["partId"] in nodes for x in q["building"]["openings"])
elif domain=="map_tile":
    t=q["terrain"]; h=t["heightsM"]; ny=len(h); nx=len(h[0])
    assert 2<=nx<=129 and 2<=ny<=129 and all(len(row)==nx for row in h)
    dx,dy=vec(t["cellSizeM"],2,True); assert all(math.isfinite(z) for row in h for z in row)
    verts=[(x*dx,y*dy,z) for y,row in enumerate(h) for x,z in enumerate(row)]
    faces=[]; walk=[]
    for y in range(ny-1):
        for x in range(nx-1):
            a=y*nx+x
            for f in [(a,a+1,a+nx+1),(a,a+nx+1,a+nx)]:
                faces.append(f); u,v,w=map(lambda j:Vector(verts[j]),f)
                slope=math.degrees((v-u).cross(w-u).angle(Vector((0,0,1))))
                walk.append({"triangle":list(f),"slopeDeg":slope,"walkable":slope<=t["maxSlopeDeg"]})
    mesh=bpy.data.meshes.new("terrain");mesh.from_pydata(verts,[],faces);mesh.update();mesh.materials.append(material(t["materialId"]))
    o=bpy.data.objects.new("terrain",mesh);scene.collection.objects.link(o);nodes["terrain"]=o
    parts.append({"id":"terrain","parentId":None,"materialId":t["materialId"]})
    physical.append({"partId":"terrain","shape":"triangle_mesh","verticesM":verts,"triangles":faces,"motionType":"static","walkability":walk,"edges":{"north":h[-1],"south":h[0],"west":[r[0] for r in h],"east":[r[-1] for r in h]}})
elif domain=="person":
    rig=q["rig"]; arm=bpy.data.armatures.new("Skeleton"); a=bpy.data.objects.new("Skeleton",arm);scene.collection.objects.link(a)
    bpy.context.view_layer.objects.active=a;a.select_set(True);bpy.ops.object.mode_set(mode="EDIT")
    for j in rig["joints"]:
        assert j["id"] not in arm.edit_bones
        b=arm.edit_bones.new(j["id"]);b.head=vec(j["headM"]);b.tail=vec(j["tailM"]);assert b.length>.001
        if j.get("parentId"):b.parent=arm.edit_bones[j["parentId"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in q["parts"]:
        mesh=box(p); bone=p["jointId"];assert bone in arm.bones
        # Segment-weighted prototype; real anatomical weights require image/mesh review.
        g=mesh.vertex_groups.new(name=bone);g.add(list(range(len(mesh.data.vertices))),1,"REPLACE")
        world=mesh.matrix_world.copy();mesh.parent=a;mesh.matrix_world=world
        mod=mesh.modifiers.new("Skin","ARMATURE");mod.object=a
        parts[-1]["jointId"]=bone;physical[-1]["jointId"]=bone
    nodes.update({b.name:a.pose.bones[b.name] for b in arm.bones})
clips=[]
for clip in q.get("actions",[]):
    assert clip["actionId"] in actions and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",clip["id"])
    used={}
    for track in clip["tracks"]:
        target=nodes[track["targetId"]]; owner=target.id_data if isinstance(target,bpy.types.PoseBone) else target
        assert track["targetId"] not in used
        used[track["targetId"]]=True
        rest=target.location.copy();target.rotation_mode="XYZ"
        keys=track["keyframes"]; assert len(keys)>=2 and keys[0]["timeSec"]==0 and keys[-1]["timeSec"]==clip["durationSec"]
        assert all(x["timeSec"]<y["timeSec"] for x,y in zip(keys,keys[1:]))
        for k in keys:
            f=1+round(k["timeSec"]*30)
            target.location=rest+vec(k.get("translationM",[0,0,0]))
            target.rotation_euler=tuple(map(radians,vec(k.get("rotationDeg",[0,0,0]))))
            target.keyframe_insert(data_path="location",frame=f);target.keyframe_insert(data_path="rotation_euler",frame=f)
        target.location=rest;target.rotation_euler=(0,0,0)
    owners={nodes[t["targetId"]].id_data if isinstance(nodes[t["targetId"]],bpy.types.PoseBone) else nodes[t["targetId"]] for t in clip["tracks"]}
    for owner in owners:
        ad=owner.animation_data;act=ad.action;act.name=clip["id"]+"_"+owner.name
        tr=ad.nla_tracks.new();tr.name=clip["id"];tr.strips.new(clip["id"],1,act);ad.action=None
    clips.append({"id":clip["id"],"actionId":clip["actionId"],"targets":list(used),"durationSec":clip["durationSec"]})
scene.frame_set(1)
out.mkdir(parents=True)
props={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
opts=dict(filepath=str(out/"candidate.glb"),export_format="GLB",export_animations=True)
if "export_animation_mode" in props:opts["export_animation_mode"]="NLA_TRACKS"
bpy.ops.export_scene.gltf(**opts)
b=(out/"candidate.glb").read_bytes();assert struct.unpack("<4sII",b[:12])==(b"glTF",2,len(b))
n,typ=struct.unpack("<I4s",b[12:20]);assert typ==b"JSON";g=json.loads(b[20:20+n]);assert g["meshes"] and g["materials"]
if domain=="person":assert g.get("skins") and all("JOINTS_0" in p["attributes"] for m in g["meshes"] for p in m["primitives"])
names=[a["name"] for a in g.get("animations",[])]
assert all(c["id"] in names for c in clips),(clips,names)
meta={"assetId":q["assetId"],"domain":domain,"status":"review_required","approvalRequired":True,"registrationReady":False,"publicationAllowed":False,"sourceMode":"structured_prototype","inferredFields":q["inferredFields"],"parts":parts,"physics":physical,"actions":clips,"animations":names,"glbSha256":hashlib.sha256(b).hexdigest(),"meshCount":len(g["meshes"]),"skinCount":len(g.get("skins",[]))}
for key in ("building","terrain","rig","reference","heightSource"): 
    if key in q:meta[key]=q[key]
(out/"candidate.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
print("VERIFIED",q["assetId"],domain,len(g["meshes"]),names)
