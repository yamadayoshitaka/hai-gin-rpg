"""Blender review projection: per-corner UVs and per-face source selection."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
src,cal,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
spec=json.loads(cal.read_text());views=[]
for v in spec["views"]:
    image=bpy.data.images.load(str((cal.parent/v["image"]).resolve()),check_existing=True)
    mat=bpy.data.materials.new("projection_"+v["id"]);mat.use_nodes=True
    nodes=mat.node_tree.nodes;tex=nodes.new("ShaderNodeTexImage");tex.image=image
    mat.node_tree.links.new(tex.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
    image.pack()
    views.append((v,mat,Vector(v["toward_camera"]).normalized()))
if len(views)<6:raise ValueError("At least six calibrated views required")
deps=bpy.context.evaluated_depsgraph_get();scene=bpy.context.scene
missing=0;total=0
for o in list(scene.objects):
    if o.type!="MESH":continue
    m=o.data;uv=m.uv_layers.new(name="ProjectedUV");m.uv_layers.active=uv
    m.materials.clear()
    for _,mat,_ in views:m.materials.append(mat)
    fallback=bpy.data.materials.new("unprojected");fallback.diffuse_color=(1,0,1,1);m.materials.append(fallback)
    for p in m.polygons:
        total+=1;center=o.matrix_world@p.center;normal=(o.matrix_world.to_3x3().inverted().transposed()@p.normal).normalized()
        candidates=[]
        for i,(v,mat,direction) in enumerate(views):
            score=normal.dot(direction)
            if score<=0:continue
            coords=[]
            for li in p.loop_indices:
                pos=o.matrix_world@m.vertices[m.loops[li].vertex_index].co
                q=(*pos,1);a,b=[sum(x*y for x,y in zip(row,q)) for row in v["world_to_uv"]]
                coords.append((a,b))
            if not all(0<=a<=1 and 0<=b<=1 for a,b in coords):continue
            hit,*_=scene.ray_cast(deps,center+direction*.0001,direction)
            if hit:continue
            candidates.append((score,i,coords))
        if not candidates:p.material_index=len(views);missing+=1;continue
        _,i,coords=max(candidates,key=lambda c:c[0]);p.material_index=i
        for li,coord in zip(p.loop_indices,coords):uv.data[li].uv=coord
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"projection-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"projection-review.glb").resolve()),export_format="GLB")
(out/"projection-audit.json").write_text(json.dumps({"status":"review_only","faces":total,"unprojected":missing,"coverage":1-missing/max(total,1),"limitations":["no seam blending","center-ray visibility only","requires world-space calibration"]}))
