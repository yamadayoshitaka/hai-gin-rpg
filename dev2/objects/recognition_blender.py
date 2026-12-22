"""Generate image-projected, hierarchical candidate GLB and explicit rigid action clips."""
import json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

root=Path(sys.argv[sys.argv.index("--")+1])
plan=json.loads((root/"recognition-plan.json").read_text())
volumes=np.load(root/"volumes.npz",allow_pickle=False)
dims=plan["dimensionsM"]; shape=plan["gridShape"]
bpy.ops.wm.read_factory_settings(use_empty=True)
atlas=bpy.data.images.load(str(root/"reference-atlas.jpg"))
atlas.pack()
materials={}
def surface(p):
    mid=p["materialId"] or "UNRESOLVED"
    if mid not in materials:
        m=bpy.data.materials.new(mid); m.use_nodes=True
        nodes=m.node_tree.nodes; shader=nodes.get("Principled BSDF")
        cfg=(p.get("material") or {}).get("pbr",{})
        shader.inputs["Roughness"].default_value=cfg.get("roughness",.6)
        shader.inputs["Metallic"].default_value=cfg.get("metallic",0)
        tex=nodes.new("ShaderNodeTexImage"); tex.image=atlas; tex.extension="EXTEND"
        m.node_tree.links.new(tex.outputs["Color"],shader.inputs["Base Color"])
        materials[mid]=m
    return materials[mid]

def position(k): return [(k[i]/shape[i]-(.5 if i<2 else 0))*dims[i] for i in range(3)]
sides=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)],3),
       ((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)],1),
       ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)],0),
       ((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)],2),
       ((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)],0),
       ((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)],0)]
def uv(k,tile):
    x,y,z=[k[i]/shape[i] for i in range(3)]
    u=(x,y,1-x,1-y)[tile]; v=z
    # Pixel center inset avoids sampling the neighboring tile.
    return ((tile%2*256+1+u*254)/512,1-((tile//2)*256+1+(1-v)*254)/512)

nodes={}
for part in plan["parts"]:
    pid=part["id"]
    node=bpy.data.objects.new(pid,None); bpy.context.collection.objects.link(node)
    nodes[pid]=node
    node["materialId"]=part["materialId"] or "UNRESOLVED"
    node["candidateOnly"]=True
    occupied=volumes[pid]; verts=[]; faces=[]; lut={}; face_uv=[]
    for i,j,k in np.argwhere(occupied):
        for (dx,dy,dz),corners,tile in sides:
            a,b,c=i+dx,j+dy,k+dz
            if 0<=a<shape[0] and 0<=b<shape[1] and 0<=c<shape[2] and occupied[a,b,c]: continue
            keys=[(int(i+u),int(j+v),int(k+w)) for u,v,w in corners]
            face=[]
            for key in keys:
                if key not in lut:
                    lut[key]=len(verts)
                    verts.append([p-q for p,q in zip(position(key),part["pivotM"])])
                face.append(lut[key])
            faces.append(face); face_uv.append([uv(key,tile) for key in keys])
    mesh=bpy.data.meshes.new(pid+"_mesh"); mesh.from_pydata(verts,[],faces); mesh.update()
    layer=mesh.uv_layers.new(name="ProjectedReference")
    for poly,coords in zip(mesh.polygons,face_uv):
        for index,xy in zip(poly.loop_indices,coords): layer.data[index].uv=xy
    mesh.materials.append(surface(part))
    obj=bpy.data.objects.new(pid+"_geometry",mesh); bpy.context.collection.objects.link(obj); obj.parent=node

parts={p["id"]:p for p in plan["parts"]}
for pid,node in nodes.items():
    p=parts[pid]; parent=p.get("parentId")
    node.parent=nodes.get(parent)
    node.location=Vector(p["pivotM"])-Vector(parts[parent]["pivotM"] if parent else [0,0,0])

scene=bpy.context.scene; scene.render.fps=30
# Capture rest offset. Independent NLA clips target explicit part pivots.
for action in plan["actions"]:
    for track in action["tracks"]:
        node=nodes[track["partId"]]; rest=node.location.copy()
        for key in track["keyframes"]:
            frame=1+round(key["timeSec"]*scene.render.fps)
            node.location=rest+Vector(key.get("translationM",[0,0,0]))
            node.rotation_euler=[math.radians(x) for x in key.get("rotationDeg",[0,0,0])]
            node.keyframe_insert(data_path="location",frame=frame)
            node.keyframe_insert(data_path="rotation_euler",frame=frame)
        anim=node.animation_data
        clip=anim.action; clip.name=action["id"]+"__"+node.name
        nla=anim.nla_tracks.new(); nla.name=action["id"]
        nla.strips.new(action["id"],1,clip)
        anim.action=None
        node.location=rest; node.rotation_euler=(0,0,0)
scene.frame_set(1)
props={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
options={"filepath":str(root/"candidate.glb"),"export_format":"GLB","export_animations":True}
if "export_animation_mode" in props: options["export_animation_mode"]="NLA_TRACKS"
elif "export_nla_strips" in props: options["export_nla_strips"]=True
bpy.ops.export_scene.gltf(**options)
