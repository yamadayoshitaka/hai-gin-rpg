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
  for obj in objects:
   if len(obj.data.polygons)<16:continue
   mod=obj.modifiers.new("Mobile LOD decimation","DECIMATE")
   mod.ratio=ratio
   bpy.context.view_layer.objects.active=obj
   bpy.ops.object.modifier_apply(modifier=mod.name)
  tris=sum(len(p.vertices)-2 for o in objects for p in o.data.polygons)
  # Preserve a strict upper bound; report failures instead of falsely approving.
  assert tris<=max(100,original*(ratio+.01)),(name,level,original,tris)
  output=folder/(f"lod-{level}.glb")
  bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB")
  assert output.stat().st_size>1000,output
  print(json.dumps({"source":name,"level":level,"original_triangles":original,"triangles":tris,"ratio":round(tris/original,4),"bytes":output.stat().st_size}))
