import bpy, sys, json
from pathlib import Path

src, out = map(Path, sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=8
audit=[]
# Bake each shared procedural material on a UV plane using its object coordinates.
for mat in list(bpy.data.materials):
    if not mat.use_nodes or not mat.name.startswith("castle_surface_"):
        continue
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    bpy.ops.mesh.primitive_plane_add(size=2)
    proxy=bpy.context.object
    proxy.data.materials.append(mat)
    baked=[]
    for channel,kind in (("Base Color","EMIT"),("Roughness","EMIT"),("Normal","NORMAL")):
        socket=bs.inputs[channel]
        if not socket.is_linked:
            continue
        source=socket.links[0].from_socket
        img=bpy.data.images.new(mat.name+"_"+channel.replace(" ","_"),width=512,height=512,alpha=False)
        if channel!="Base Color": img.colorspace_settings.name="Non-Color"
        target=nodes.new("ShaderNodeTexImage")
        target.image=img
        nodes.active=target
        output=next(n for n in nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
        old=output.inputs["Surface"].links[0].from_socket
        emission=None
        if kind=="EMIT":
            emission=nodes.new("ShaderNodeEmission")
            links.new(source,emission.inputs["Color"])
            links.new(emission.outputs[0],output.inputs["Surface"])
        try:
            bpy.ops.object.bake(type=kind,margin=8)
            img.pack()
        finally:
            if emission:
                nodes.remove(emission)
                links.new(old,output.inputs["Surface"])
        baked.append((channel,target))
    bpy.data.objects.remove(proxy,do_unlink=True)
    for channel,target in baked:
        if channel=="Normal":
            normal=nodes.new("ShaderNodeNormalMap")
            links.new(target.outputs["Color"],normal.inputs["Color"])
            links.new(normal.outputs["Normal"],bs.inputs[channel])
        else:
            links.new(target.outputs["Color"],bs.inputs[channel])
    audit.append({"material":mat.name,"channels":[c for c,_ in baked],"resolution":512})
# Supply UVs for meshes without them.
for obj in list(scene.objects):
    if obj.type!="MESH" or obj.data.uv_layers: continue
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project()
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"material-review.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"material-review.glb"),export_format="GLB",export_extras=True)
(out/"material-audit.json").write_text(json.dumps(audit,indent=2))
