#!/usr/bin/env python3
"""Generate same-source tree LODs with Blender; preserve the source GLB and registry IDs."""
import bpy, json, pathlib, sys
from mathutils import Vector

root=pathlib.Path(sys.argv[-1]).resolve()
targets=[("NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE",16740),("NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE",19320)]
for name,_ in targets:
 folder=root/name
 source=folder/"candidate.glb"
 assert source.is_file(),source
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(source))
 meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
 assert meshes,name
 for o in meshes:
  print("TREE_PART",json.dumps({"tree":name,"object":o.name,"polygons":len(o.data.polygons),"materials":[{"name":m.name if m else None,"color":list(m.diffuse_color) if m else None} for m in o.data.materials]}))
 original=sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)
 assert original>0,(name,original)
 for level,ratio in (("near",.25),("mid",.05),("far",.02)):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.gltf(filepath=str(source))
  objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
  # Bark and foliage share one source mesh. Split by material so trunk survives.
  for obj in list(objects):
   bpy.ops.object.select_all(action="DESELECT")
   obj.select_set(True)
   bpy.context.view_layer.objects.active=obj
   bpy.ops.object.mode_set(mode="EDIT")
   bpy.ops.mesh.select_all(action="SELECT")
   bpy.ops.mesh.separate(type="MATERIAL")
   bpy.ops.object.mode_set(mode="OBJECT")
  objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
  bark_original=0
  for obj in objects:
   mat=obj.active_material
   is_bark=bool(mat and "Bark" in mat.name)
   original_part=sum(len(p.vertices)-2 for p in obj.data.polygons)
   if is_bark:bark_original+=original_part
   if len(obj.data.polygons)<16:continue
   # Preserve trunk/primary branches; reduce leaf cards more aggressively.
   # Overall triangle budget may exceed 2% when bark alone exceeds that.
   part_ratio=max(.65,ratio) if is_bark else ratio
   mod=obj.modifiers.new("Material-aware mobile LOD","DECIMATE")
   mod.ratio=part_ratio
   bpy.context.view_layer.objects.active=obj
   bpy.ops.object.modifier_apply(modifier=mod.name)
  tris=sum(len(p.vertices)-2 for o in objects for p in o.data.polygons)
  bark_remaining=sum(len(p.vertices)-2 for o in objects if o.active_material and "Bark" in o.active_material.name for p in o.data.polygons)
  assert bark_remaining>=bark_original*.60,(name,level,bark_original,bark_remaining)
  assert tris<=original,(name,level,original,tris)
  print("LOD_MATERIAL_AUDIT",json.dumps({"tree":name,"level":level,"original":original,"total":tris,"bark_original":bark_original,"bark_remaining":bark_remaining}))
  output=folder/(f"lod-{level}.glb")
  bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB")
  assert output.stat().st_size>1000,output
  print(json.dumps({"source":name,"level":level,"original_triangles":original,"triangles":tris,"ratio":round(tris/original,4),"bytes":output.stat().st_size}))
