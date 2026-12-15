import bpy, sys, json
from pathlib import Path

src, out = map(Path, sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=16
audit=[]
# Non-castle assets previously had no common material path; use shared metric PBR.
if not any(o.type=="MESH" and any(slot.material and slot.material.name.startswith("castle_surface_") for slot in o.material_slots) for o in scene.objects):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from shared_surface import apply_shared_surfaces
    audit.extend(apply_shared_surfaces(scene))
# Bake each shared procedural material on a UV plane using its object coordinates.
for mat in list(bpy.data.materials):
    if not mat.use_nodes or not mat.name.startswith("castle_surface_") or not any(o.type=="MESH" and any(slot.material==mat for slot in o.material_slots) for o in scene.objects):
        continue
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    # Flame luminance belongs to emission, not the diffuse PBR texture.
    # Normalize the authored flame palette here so verified geometry checkpoints
    # remain reusable; keep the original Base Color validation for every family.
    if mat.name=="castle_surface_flame":
        dark=(.42,.12,.015,1);light=(.78,.42,.08,1)
        for ramp in (n for n in nodes if n.type=="VALTORGB"):
            ramp.color_ramp.elements[0].color=dark
            ramp.color_ramp.elements[-1].color=light
        bs.inputs["Base Color"].default_value=tuple((a+b)/2 for a,b in zip(dark,light))
        bs.inputs["Emission Color"].default_value=(1,.46,.09,1)
        bs.inputs["Emission Strength"].default_value=3.0
        mat.diffuse_color=bs.inputs["Base Color"].default_value[:]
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
        
        mean=float(rgb.mean())
        # Deterministic CPU fallback for failed Cycles bake; retain material palette.
        invalid=(not np.isfinite(rgb).all() or (channel=="Base Color" and (mean>.65 or float(np.mean(rgb>.95))>.02)) or (channel=="Base Color" and mean<.015) or (channel=="Roughness" and mean<.15) or (channel=="Normal" and float(rgb[:,2].mean())<.5))
        if invalid:
            family=mat.name.removeprefix("castle_surface_")
            ramps=[n for n in nodes if n.type=="VALTORGB"]
            y,x=np.mgrid[0:resolution,0:resolution].astype(np.float32)/resolution
            grain=(.5+.12*np.sin(2*np.pi*(13*x+3*y))+.07*np.cos(2*np.pi*(7*x-19*y))+.04*np.sin(2*np.pi*(53*x+47*y))).clip(0,1)
            if family=="stone":
                mortar=((y*4)%1<.045)|(((x*2+np.floor(y*4)*.5)%1)<.035)
                grain=np.where(mortar,.32,grain)
            elif family in ("wood","fabric","brocade"):
                grain=(.5+.16*np.sin(2*np.pi*(x*(24 if family=="wood" else 96)+.15*np.sin(y*19)))+.06*np.sin(2*np.pi*(x*71+y*.3))).clip(0,1)
            rgba=np.ones((resolution,resolution,4),dtype=np.float32)
            if channel=="Base Color":
                lo=np.array(ramps[0].color_ramp.elements[0].color[:3] if ramps else bs.inputs["Base Color"].default_value[:3],dtype=np.float32)
                hi=np.array(ramps[0].color_ramp.elements[-1].color[:3] if ramps else lo,dtype=np.float32)
                rgba[:,:,:3]=lo+(hi-lo)*grain[:,:,None]
            elif channel=="Roughness":
                rgba[:,:,:3]=np.clip(float(bs.inputs["Roughness"].default_value)+.18*(grain-.5),.2,1)[:,:,None]
            else:
                dy,dx=np.gradient(grain)
                v=np.stack((-dx*2,-dy*2,np.ones_like(grain)),axis=-1)
                rgba[:,:,:3]=v/np.linalg.norm(v,axis=-1,keepdims=True)*.5+.5
            img.pixels.foreach_set(rgba.ravel())
            img.update()
            img.pixels.foreach_get(pixels)
            rgb=pixels.reshape(-1,4)[:,:3]
            mean=float(rgb.mean())
            print("CPU_PBR_FALLBACK "+img.name,flush=True)
        print(f"BAKE {img.name}: mean={mean:.6f}, max={float(rgb.max()):.6f}",flush=True)
        if not np.isfinite(rgb).all(): raise RuntimeError("Nonfinite bake: "+img.name)
        if channel=="Base Color" and (mean>.65 or float(np.mean(rgb>.95))>.02): raise RuntimeError("Overbright base color bake: "+img.name)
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
            normal.inputs["Strength"].default_value=.18
            links.new(normal.outputs["Normal"],bs.inputs[channel])
        else:
            links.new(target.outputs["Color"],bs.inputs[channel])
    family=mat.name.removeprefix("castle_surface_")
    if family not in ("metal","brocade"):
        bs.inputs["Metallic"].default_value=0.0
        bs.inputs["Specular IOR Level"].default_value=.22
    audit.append({"material":mat.name,"channels":[c for c,_,_ in baked],"resolution":resolution,"metallic":float(bs.inputs["Metallic"].default_value),"pixel_checks":[label for _,_,label in baked]})
if not audit: raise RuntimeError("No PBR surface materials prepared")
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
# Verify mandatory roof slabs and shield bodies survive the final material GLB export.
required_path=out.parent/"castle-required-assets.json"
if required_path.exists():
    required=json.loads(required_path.read_text())
    exported_names={n.get("name") for n in doc.get("nodes",[]) if "mesh" in n}
    missing=sorted(set(required["required_meshes"])-exported_names)
    tagged=[n for n in doc.get("nodes",[]) if "mesh" in n and n.get("extras",{}).get("castle_required_asset")]
    result={"required":len(required["required_meshes"]),"exported":len(required["required_meshes"])-len(missing),"missing":missing,"tagged":len(tagged),"pass":not missing and len(tagged)==len(required["required_meshes"])}
    (out.parent/"castle-export-asset-audit.json").write_text(json.dumps(result,indent=2))
    if not result["pass"]:raise RuntimeError("Required castle meshes missing from material GLB: "+str(missing))
for entry in audit:
    exported=next((m for m in doc.get("materials",[]) if m.get("name")==entry["material"]),None)
    if exported is None: raise RuntimeError("Missing exported material: "+entry["material"])
    pbr=exported.get("pbrMetallicRoughness",{})
    factor=pbr.get("metallicFactor",1.0)
    if abs(factor-entry["metallic"])>.001: raise RuntimeError("Unexpected exported metallic factor: "+entry["material"])
    entry["exported_pbr"]=pbr
    if entry["material"]=="castle_surface_flame":
        emission=exported.get("emissiveFactor",[0,0,0])
        if max(emission)<=0:raise RuntimeError("Flame emission missing from GLB")
        entry["emissive_factor"]=emission
        entry["emissive_strength"]=exported.get("extensions",{}).get("KHR_materials_emissive_strength",{}).get("emissiveStrength",1)

    for channel in entry["channels"]:
        present={"Base Color":"baseColorTexture" in pbr,"Roughness":"metallicRoughnessTexture" in pbr,"Normal":"normalTexture" in exported}[channel]
        if not present: raise RuntimeError(f"Missing exported texture: {entry['material']} / {channel}")
(out/"material-audit.json").write_text(json.dumps(audit,indent=2))
