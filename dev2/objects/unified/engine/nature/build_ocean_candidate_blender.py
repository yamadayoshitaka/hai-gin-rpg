#!/usr/bin/env python3
"""DEV2 unapproved ocean tile review candidate; never edits registry or 2D.
Usage: blender -b --python build_ocean_candidate_blender.py -- OUTPUT_DIR
Three LODs share identical perimeter heights to avoid tile seams.
"""
import bpy, math, json, sys
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if len(args)!=1: raise SystemExit("OUTPUT_DIR required")
out=Path(args[0]);out.mkdir(parents=True,exist_ok=True)
results=[]
for lod,subdiv in (("near",64),("mid",32),("far",12)):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 verts=[];faces=[];uvs=[]
 # Flat boundaries permit adjacent ocean tiles to meet without cracks.
 for y in range(subdiv+1):
  for x in range(subdiv+1):
   u=x/subdiv;v=y/subdiv
   edge=min(x,y,subdiv-x,subdiv-y)
   fade=min(1.0,edge/4.0)
   # Superposed swell and short chop; edge fade keeps all adjacent tiles watertight.
   wave=(.18*math.sin(u*13.4+v*8.2)+.085*math.sin(u*29.7-v*17.1)+.038*math.sin(u*63.2+v*37.9)+.025*math.sin(u*91.7-v*72.3))*fade
   verts.append(((u-.5)*32,(v-.5)*32,wave))
 for y in range(subdiv):
  for x in range(subdiv):
   i=y*(subdiv+1)+x
   faces.extend(((i,i+1,i+subdiv+2),(i,i+subdiv+2,i+subdiv+1)))
 assert all(abs(verts[y*(subdiv+1)+x][2])<1e-9 for y in range(subdiv+1) for x in range(subdiv+1) if x in (0,subdiv) or y in (0,subdiv)), "OCEAN_PERIMETER_MUST_BE_FLAT"
 assert all(math.isfinite(z) for _,_,z in verts), "OCEAN_VERTEX_NONFINITE"
 mesh=bpy.data.meshes.new("OceanGrid_"+lod);mesh.from_pydata(verts,[],faces);mesh.update()
 uv=mesh.uv_layers.new(name="OceanUV")
 for poly in mesh.polygons:
  for li in poly.loop_indices:
   co=mesh.vertices[mesh.loops[li].vertex_index].co
   uv.data[li].uv=((co.x+16)/32,(co.y+16)/32)
 obj=bpy.data.objects.new("OCEAN_SURFACE_CANDIDATE_"+lod,mesh)
 bpy.context.collection.objects.link(obj)
 mat=bpy.data.materials.new("OCEAN_WATER_REVIEW_ONLY")
 mat.use_nodes=True;bs=mat.node_tree.nodes.get("Principled BSDF")
 bs.inputs["Base Color"].default_value=(.038,.205,.255,1)
 bs.inputs["Roughness"].default_value=.23
 bs.inputs["Metallic"].default_value=0
 # Physically reflective dielectric; no metallic ocean or fake photographic claim.
 if "IOR" in bs.inputs: bs.inputs["IOR"].default_value=1.333
 if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value=.08
 mesh.materials.append(mat)
 for poly in mesh.polygons: poly.use_smooth=True
 bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
 target=out/("ocean-"+lod+".glb")
 bpy.ops.export_scene.gltf(filepath=str(target),export_format="GLB",use_selection=True)
 results.append({"lod":lod,"file":target.name,"triangles":len(faces),"bytes":target.stat().st_size,"grid":subdiv,"perimeterHeightMeters":0,"tileSizeMeters":32,"perimeterVerified":True})
(out/"ocean-candidate.json").write_text(json.dumps({
 "objectId":"NATURE_OCEAN_SURFACE_CANDIDATE_001","categoryId":"map_tile",
 "approved":False,"registrationReady":False,"publicationAllowed":False,
 "registryMutation":False,"mapMutation":False,
 "materialSource":"procedural placeholder; NOT photographic PBR",
 "animation":"NOT_IMPLEMENTED","shorelineFoam":"NOT_IMPLEMENTED",
 "visualReviewPassed":False,"photorealismVerified":False,
 "requiredEvidence":["photographic licensed PBR","wave motion","shoreline and shallow-water transitions","individual renders","mobile LOD regression","master registration after review"],
 "models":results
},indent=2),encoding="utf-8")
assert results[0]["triangles"]>results[1]["triangles"]>results[2]["triangles"]
print("OCEAN_REVIEW_ONLY_GENERATED",results)
