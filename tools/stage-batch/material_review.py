import bpy, sys, json
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:]
src,out=map(Path,args)
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
out.mkdir(parents=True,exist_ok=True)
palette={"stone":((.32,.29,.25,1),.85),"wood":((.24,.13,.065,1),.78),"metal":((.35,.37,.39,1),.35),"leaf":((.08,.19,.055,1),.82)}
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    if not o.data.materials:
        key=next((k for k in palette if k in o.name.lower()),"stone")
        color,rough=palette[key]
        mat=bpy.data.materials.get("review_"+key)
        if mat is None:
            mat=bpy.data.materials.new("review_"+key);mat.use_nodes=True
            n=mat.node_tree.nodes;links=mat.node_tree.links
            bs=n.get("Principled BSDF");bs.inputs["Base Color"].default_value=color;bs.inputs["Roughness"].default_value=rough
            bs.inputs["Metallic"].default_value=.75 if key=="metal" else 0
            noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=35
            bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.18;bump.inputs["Distance"].default_value=.025
            links.new(noise.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        o.data.materials.append(mat)
    o.data.calc_loop_triangles()
# Generate portable UVs for meshes lacking them.
for o in bpy.context.scene.objects:
    if o.type!="MESH" or o.data.uv_layers: continue
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project();bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=str((out/"material-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"material-review.glb").resolve()),export_format="GLB")
(out/"material-audit.json").write_text(json.dumps({"status":"review_only","source":str(src),"triangles":sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=="MESH"),"limitations":["fallback materials are not original artwork textures","procedural bump may not export to GLB","visual match unverified"]},indent=2))
