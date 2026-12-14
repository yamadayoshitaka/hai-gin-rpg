import bpy, sys, json
from pathlib import Path

src, out = map(Path, sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=16
audit=[]
# Bake each shared procedural material on a UV plane using its object coordinates.
for mat in list(bpy.data.materials):
    if not mat.use_nodes or not mat.name.startswith("castle_surface_") or not any(o.type=="MESH" and any(slot.material==mat for slot in o.material_slots) for o in scene.objects):
        continue
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    bpy.ops.mesh.primitive_plane_add(size=2)
    proxy=bpy.context.object
    bake_mat=mat.copy()
    proxy.data.materials.append(bake_mat)
    nodes=bake_mat.node_tree.nodes
    links=bake_mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    # Isolate the bake plane from castle geometry and occlusion.
    hidden=[o for o in scene.objects if o!=proxy and not o.hide_render]
    for o in hidden: o.hide_render=True
    resolution=2048 if mat.name.endswith(("stone","wood","fabric","brocade")) else 1024
    # Use a common UV coordinate domain for the shared texture and proxy.
    for node in nodes:
        if node.type=="TEX_COORD":
            for link in list(node.outputs["Object"].links):
                dest=link.to_socket
                links.remove(link)
                links.new(node.outputs["UV"],dest)
    baked=[]
    scene.render.bake.use_selected_to_active=False
    scene.render.bake.use_clear=True
    for channel,kind in (("Base Color","EMIT"),("Roughness","EMIT"),("Normal","NORMAL")):
        socket=bs.inputs[channel]
        if not socket.is_linked and channel!="Roughness":
            continue
        source=socket.links[0].from_socket if socket.is_linked else None
        img=bpy.data.images.new(mat.name+"_"+channel.replace(" ","_"),width=resolution,height=resolution,alpha=False)
        if channel!="Base Color": img.colorspace_settings.name="Non-Color"
        target=nodes.new("ShaderNodeTexImage")
        target.image=img
        target.extension="REPEAT"
        target.interpolation="Linear"
        for node in nodes: node.select=False
        target.select=True
        nodes.active=target
        bpy.ops.object.select_all(action="DESELECT")
        proxy.select_set(True)
        bpy.context.view_layer.objects.active=proxy
        output=next(n for n in nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
        old=output.inputs["Surface"].links[0].from_socket
        emission=None
        if kind=="EMIT":
            emission=nodes.new("ShaderNodeEmission")
            if source is not None:
                links.new(source,emission.inputs["Color"])
            else:
                value=float(socket.default_value)
                emission.inputs["Color"].default_value=(value,value,value,1)
            links.new(emission.outputs[0],output.inputs["Surface"])
        try:
            # Creating the emission node can change the active bake target.
            for node in nodes: node.select=False
            target.select=True
            nodes.active=target
            bpy.context.view_layer.update()
            bpy.ops.object.bake(type=kind,margin=16)
            if not img.has_data or tuple(img.size)!=(resolution,resolution):
                raise RuntimeError(f"Bake image missing or invalid: {img.name}")
            img.update()
        finally:
            if emission:
                nodes.remove(emission)
                links.new(old,output.inputs["Surface"])
        # Validate actual baked pixels, not merely image presence.
        import numpy as np
        pixels=np.empty(len(img.pixels),dtype=np.float32)
        img.pixels.foreach_get(pixels)
        rgb=pixels.reshape(-1,4)[:,:3]
        if not np.isfinite(rgb).all(): raise RuntimeError("Nonfinite bake: "+img.name)
        mean=float(rgb.mean())
        print(f"BAKE {img.name}: mean={mean:.6f}, max={float(rgb.max()):.6f}",flush=True)
        if channel=="Base Color" and mean<.015: raise RuntimeError("Black base color bake: "+img.name)
        if channel=="Roughness" and mean<.15: raise RuntimeError("Excessively glossy bake: "+img.name)
        if channel=="Normal" and float(rgb[:,2].mean())<.5: raise RuntimeError("Invalid tangent normal bake: "+img.name)
        img.pack()
        if not img.packed_file: raise RuntimeError("Bake image not packed: "+img.name)
        target.label=f"{channel} mean={mean:.4f}"
        baked.append((channel,img, target.label))
    for o in hidden: o.hide_render=False
    bpy.data.objects.remove(proxy,do_unlink=True)
    bpy.data.materials.remove(bake_mat)
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    for channel,img,label in baked:
        target=nodes.new("ShaderNodeTexImage")
        target.image=img
        target.label=label
        target.extension="REPEAT"
        if channel=="Normal":
            normal=nodes.new("ShaderNodeNormalMap")
            links.new(target.outputs["Color"],normal.inputs["Color"])
            links.new(normal.outputs["Normal"],bs.inputs[channel])
        else:
            links.new(target.outputs["Color"],bs.inputs[channel])
    family=mat.name.removeprefix("castle_surface_")
    if family not in ("metal","brocade"):
        bs.inputs["Metallic"].default_value=0.0
    audit.append({"material":mat.name,"channels":[c for c,_,_ in baked],"resolution":resolution,"metallic":float(bs.inputs["Metallic"].default_value),"pixel_checks":[label for _,_,label in baked]})
if not audit: raise RuntimeError("No castle surface materials baked")
for entry in audit:
    missing={"Base Color","Roughness","Normal"}-set(entry["channels"])
    if missing:raise RuntimeError(f"Incomplete PBR material {entry['material']}: {sorted(missing)}")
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
bpy.ops.export_scene.gltf(filepath=str(out/"material-review.glb"),export_format="GLB",export_extras=True,export_lights=True)
import struct
glb=out/"material-review.glb"
with glb.open("rb") as f:
    magic,version,total=struct.unpack("<4sII",f.read(12))
    if magic!=b"glTF" or version!=2 or total!=glb.stat().st_size:
        raise RuntimeError("Invalid material review GLB")
    length,kind=struct.unpack("<I4s",f.read(8))
    if kind!=b"JSON": raise RuntimeError("GLB JSON chunk missing")
    doc=json.loads(f.read(length))
for entry in audit:
    exported=next((m for m in doc.get("materials",[]) if m.get("name")==entry["material"]),None)
    if exported is None: raise RuntimeError("Missing exported material: "+entry["material"])
    pbr=exported.get("pbrMetallicRoughness",{})
    factor=pbr.get("metallicFactor",1.0)
    if abs(factor-entry["metallic"])>.001: raise RuntimeError("Unexpected exported metallic factor: "+entry["material"])
    entry["exported_pbr"]=pbr
    for channel in entry["channels"]:
        present={"Base Color":"baseColorTexture" in pbr,"Roughness":"metallicRoughnessTexture" in pbr,"Normal":"normalTexture" in exported}[channel]
        if not present: raise RuntimeError(f"Missing exported texture: {entry['material']} / {channel}")
(out/"material-audit.json").write_text(json.dumps(audit,indent=2))
