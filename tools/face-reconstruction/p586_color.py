import bpy,sys,json
from pathlib import Path
from mathutils import Color
src,config,out=map(Path,sys.argv[sys.argv.index("--")+1:][:3])
cfg=json.loads(config.read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
audit={}
for obj in bpy.context.scene.objects:
    if obj.type!="MESH" or not obj.name.startswith("hair_") or "accessory" in obj.name: continue
    if obj.name not in cfg: continue
    gain=cfg[obj.name]
    if len(gain)!=3 or any(not .85<=float(x)<=1.15 for x in gain): raise ValueError("Color gain outside safe range")
    for slot in obj.material_slots:
        if not slot.material: continue
        slot.link="OBJECT"
        slot.material=slot.material.copy()
        mat=slot.material
        if not mat.use_nodes: continue
        for node in list(mat.node_tree.nodes):
            if node.type!="BSDF_PRINCIPLED": continue
            inp=node.inputs["Base Color"]
            if inp.is_linked:
                source=inp.links[0].from_socket
                mul=mat.node_tree.nodes.new("ShaderNodeMixRGB")
                mul.blend_type="MULTIPLY"
                mul.inputs[0].default_value=1
                mul.inputs[2].default_value=(*gain,1)
                mat.node_tree.links.new(source,mul.inputs[1])
                mat.node_tree.links.new(mul.outputs[0],inp)
            else:
                c=inp.default_value
                inp.default_value=(*(min(1,max(0,c[i]*gain[i])) for i in range(3)),c[3])
        audit[obj.name]=gain
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"P586_color.blend"))
(out/"color_audit.json").write_text(json.dumps({"applied":audit,"glb_export_verified":False},indent=2))
