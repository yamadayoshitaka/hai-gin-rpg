"""Review-only surface refinement; authored UV atlas required for material preview."""
import bpy,sys,json
from pathlib import Path
src,out,atlas=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
out.mkdir(parents=True,exist_ok=True)
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes: raise RuntimeError("No meshes")
for obj in meshes:
    bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
    smooth=obj.modifiers.new("Conservative smoothing","SMOOTH");smooth.factor=.25;smooth.iterations=2
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    dec=obj.modifiers.new("Review reduction","DECIMATE");dec.ratio=.35
    bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.uv.smart_project();bpy.ops.object.mode_set(mode="OBJECT")
    mat=bpy.data.materials.new("Unregistered atlas preview");mat.use_nodes=True
    tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(atlas.resolve()),check_existing=True)
    mat.node_tree.links.new(tex.outputs["Color"],mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    obj.data.materials.clear();obj.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"surface-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"surface-review.glb").resolve()),export_format="GLB")
(out/"surface-audit.json").write_text(json.dumps({"status":"review_only","limitations":["smart UV not calibrated projection","reduction not regression checked","no animation or interiors"]}))
