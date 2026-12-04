"""Create, inspect, render and export the P275 recovered neutral head in Blender."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector
root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out=root/"review";out.mkdir(exist_ok=True)
d=np.load(root/"selected.npz");v=d["vertices"];f=d["faces"];rgb=d["rgb"]/255.
# Original P224 coordinate system: +Y up, +Z front.
# Blender: +Z up, -Y front. Rotation preserves handedness.
V=np.c_[v[:,0],-v[:,2],v[:,1]]
bpy.ops.wm.read_factory_settings(use_empty=True)
m=bpy.data.meshes.new("Iris_P224_P226_restored");m.from_pydata(V.tolist(),[],f.tolist());m.update();assert not m.validate()
ob=bpy.data.objects.new("Iris_P275_neutral_REVIEW",m);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
for p in m.polygons:p.use_smooth=True
lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
col=m.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT");col.data.foreach_set("color",np.c_[lin,np.ones(len(lin))].astype(np.float32).ravel());m.color_attributes.active_color=col
mat=bpy.data.materials.new("Source_projection_unlit_review");mat.use_nodes=True
n=mat.node_tree.nodes;n.clear();vc=n.new("ShaderNodeVertexColor");vc.layer_name="SourceRGB";em=n.new("ShaderNodeEmission");outnode=n.new("ShaderNodeOutputMaterial");mat.node_tree.links.new(vc.outputs["Color"],em.inputs["Color"]);mat.node_tree.links.new(em.outputs[0],outnode.inputs["Surface"]);m.materials.append(mat)
sc=bpy.context.scene;sc.render.engine="BLENDER_WORKBENCH";sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=95;sc.view_settings.view_transform="Standard"
sc.world=bpy.data.worlds.new("ReviewWorld");sc.world.color=(.09,.09,.09)
sh=sc.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_specular_highlight=False
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=320/680;sc.camera=cam
# Use exact calibrated frame, not automatic fit. +Z center=(CY-160)/S.
target=Vector((0,0,(230.4-160)/680))
angles=[0,22.5,45,67.5,90,180,270,315]
for mode in ("clay","color"):
    sh.light="STUDIO" if mode=="clay" else "FLAT";sh.color_type="SINGLE" if mode=="clay" else "VERTEX";sh.single_color=(.68,.65,.61)
    for a in angles:
        t=math.radians(a);cam.location=target+Vector((-math.sin(t),-math.cos(t),0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        sc.render.filepath=str(out/f"{mode}_{a:g}.jpg");bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
bpy.ops.wm.save_as_mainfile(filepath=str(out/"iris_P275_REVIEW.blend"))
path=out/"iris_P275_REVIEW.glb";bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path))
a=json.loads((root/"audit.json").read_text());a.update(blender_version=bpy.app.version_string,glb_reimported=any(o.type=="MESH" for o in bpy.data.objects));assert a["glb_reimported"]
(out/"used_images_and_audit.json").write_text(json.dumps(a,indent=2))
