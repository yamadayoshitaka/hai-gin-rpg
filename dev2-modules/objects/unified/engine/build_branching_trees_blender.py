#!/usr/bin/env python3
"""Unapproved procedural branching-tree candidates; independent of person rig and registry."""
import bpy, math, random, json, argparse, sys
from pathlib import Path
from mathutils import Vector
p=argparse.ArgumentParser()
p.add_argument("--output",required=True)
p.add_argument("--pbr-dir",help="Optional licensed bark/leaf PBR bundle; no master promotion")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
results=[]
pbr_dir=Path(a.pbr_dir).resolve() if a.pbr_dir else None
pbr_manifest=None
if pbr_dir:
 pbr_manifest=json.loads((pbr_dir/"manifest.json").read_text(encoding="utf-8"))
 if pbr_manifest.get("license") not in ("CC0-1.0","CC-BY-4.0"):
  raise ValueError("TREE_PBR_LICENSE_NOT_ACCEPTED")
 if not pbr_manifest.get("sourceUrl") or not pbr_manifest.get("attribution"):
  raise ValueError("TREE_PBR_PROVENANCE_MISSING")
 for kind in ("bark","leaf"):
  maps=pbr_manifest.get("materials",{}).get(kind,{})
  for channel in ("baseColor","normal","roughness"):
   filename=maps.get(channel)
   if not isinstance(filename,str) or Path(filename).name!=filename or not (pbr_dir/filename).is_file():
    raise ValueError("TREE_PBR_MAP_MISSING_OR_UNSAFE: "+kind+"/"+channel)
def attach_pbr(material,kind):
 if not pbr_manifest:return
 nodes=material.node_tree.nodes;links=material.node_tree.links
 bs=nodes.get("Principled BSDF")
 def load(channel):
  image=bpy.data.images.load(str(pbr_dir/pbr_manifest["materials"][kind][channel]),check_existing=True)
  image.pack()
  if channel!="baseColor":image.colorspace_settings.name="Non-Color"
  tex=nodes.new("ShaderNodeTexImage");tex.image=image;tex.name=kind+" licensed "+channel
  return tex
 links.new(load("baseColor").outputs["Color"],bs.inputs["Base Color"])
 links.new(load("roughness").outputs["Color"],bs.inputs["Roughness"])
 normal=nodes.new("ShaderNodeNormalMap");normal.inputs["Strength"].default_value=.65
 links.new(load("normal").outputs["Color"],normal.inputs["Color"])
 links.new(normal.outputs["Normal"],bs.inputs["Normal"])

for species in ("broadleaf_tree","conifer_tree"):
 for lod in ("near","mid","far"):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  random.seed(4207 if species=="broadleaf_tree" else 4211)
  scene=bpy.context.scene
  bark=bpy.data.materials.new("Bark_rough");bark.diffuse_color=(.19,.105,.052,1);bark.use_nodes=True
  bark.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.94
  bark.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.19,.105,.052,1)
  # Procedural bark bump and color variation; no unlicensed external textures.
  bark_nodes=bark.node_tree.nodes
  noise=bark_nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=24
  noise.inputs["Detail"].default_value=4
  bump=bark_nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.28;bump.inputs["Distance"].default_value=.035
  bark.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
  bark.node_tree.links.new(bump.outputs["Normal"],bark_nodes.get("Principled BSDF").inputs["Normal"])
  leaf=bpy.data.materials.new("Leaf_canopy");leaf.diffuse_color=(.095,.27,.075,1);leaf.use_nodes=True
  leaf.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.72
  leaf.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.095,.27,.075,1)
  leaf_nodes=leaf.node_tree.nodes
  leaf_noise=leaf_nodes.new("ShaderNodeTexNoise");leaf_noise.inputs["Scale"].default_value=8
  leaf_ramp=leaf_nodes.new("ShaderNodeValToRGB")
  leaf_ramp.color_ramp.elements[0].color=(.035,.11,.015,1)
  leaf_ramp.color_ramp.elements[1].color=(.16,.38,.055,1)
  leaf.node_tree.links.new(leaf_noise.outputs["Fac"],leaf_ramp.inputs["Fac"])
  # Keep exported GLB leaves green: procedural color links are not reliably exported.
  # Noise/ramp remain review-only; the glTF PBR baseColorFactor is the mobile fallback.
  leaf.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.10,.28,.055,1)
  attach_pbr(bark,"bark")
  attach_pbr(leaf,"leaf")
  # Branches use tapered connected cylinders, not a single trunk plus spherical crowns.
  def segment(start,end,r0,r1,mat,sides=7):
   d=Vector(end)-Vector(start)
   mid=(Vector(start)+Vector(end))/2
   bpy.ops.mesh.primitive_cone_add(vertices=sides,radius1=r0,radius2=r1,depth=d.length,location=mid)
   obj=bpy.context.object;obj.rotation_euler=d.to_track_quat("Z","Y").to_euler()
   obj.data.materials.append(mat)
  height=5.6 if species=="broadleaf_tree" else 7.
  for j in range(9):
   lo=height*.70*j/9;hi=height*.70*(j+1)/9
   segment((.07*math.sin(j*.3),.05*math.cos(j*.4),lo),(.07*math.sin((j+1)*.3),.05*math.cos((j+1)*.4),hi),.28*(1-j/11),.28*(1-(j+1)/11),bark,10 if lod=="near" else 6)
  # Species-specific layered canopy: conifers keep a tapered silhouette,
  # broadleaf trees spread a wider, irregular crown. LODs retain coverage.
  foliage_vertices=[];foliage_faces=[]
  levels={"near":28,"mid":24,"far":17}[lod]
  for j in range(levels):
   az=j*2.399963+random.uniform(-.18,.18)
   if species=="broadleaf_tree":
    z=height*(.36+.48*(j+.5)/levels)+random.uniform(-.24,.24)
    crown_t=(z/height-.36)/.48
    radius=2.0*(.72+.28*math.sin(math.pi*max(0,min(1,crown_t))))
   else:
    z=height*(.20+.69*(j+.5)/levels)+random.uniform(-.12,.12)
    radius=2.1*(1.0-(z/height-.20)/.83)
   # Preserve a broadleaf dome and a conifer's dense lower skirt.
   # Review-only shape adjustment; no registry/approved-model mutation.
   if species=="broadleaf_tree":
    radius*=1.34
   else:
    radius*=1.16
   radius*=random.uniform(.80,1.17)
   start=Vector((.05*math.sin(z),.04*math.cos(z),z))
   tip=Vector((math.cos(az)*radius,math.sin(az)*radius,z+random.uniform(-.18,.32)))
   segment(start,tip,.10 if lod=="near" else .075,.012,bark,7 if lod=="near" else 5)
   twigs={"near":6,"mid":5,"far":4}[lod]
   for k in range(twigs):
    t=(k+.65)/(twigs+.7);origin=start.lerp(tip,t)
    tangent=Vector((math.cos(az+(k%2-.5)*1.2),math.sin(az+(k%2-.5)*1.2),random.uniform(-.1,.5)))
    endpoint=origin+tangent*(.40+.38*random.random())
    if lod=="near":segment(origin,endpoint,.022,.004,bark,5)
    leaf_count={"near":9,"mid":8,"far":7}[lod]
    for n in range(leaf_count):
     if species=="conifer_tree":
      # Structural redesign: staggered radial needle whorls along each twig.
      # Keep the existing leaf-face count and LOD triangle budgets.
      phase=2*math.pi*((n*0.61803398875+k*.173)%1)
      axis=(endpoint-origin).normalized()
      radial=Vector((math.cos(phase),math.sin(phase),.23*math.sin(2*phase)))
      radial=(radial-axis*radial.dot(axis)).normalized()
      pos=origin.lerp(endpoint,(n+.5)/leaf_count)+radial*.035
      direction=(radial*.78+axis*.40).normalized()
     else:
      pos=endpoint+Vector((random.uniform(-.24,.24),random.uniform(-.24,.24),random.uniform(-.22,.25)))
      direction=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-.25,.9))).normalized()
     side=direction.cross(Vector((0,0,1)))
     if side.length<.05:side=direction.cross(Vector((0,1,0)))
     side.normalize()
     length=(.53 if species=="conifer_tree" else .36)*random.uniform(.75,1.25)
     width=(.075 if species=="conifer_tree" else .17)*random.uniform(.8,1.2)
     base=pos-direction*length*.42
     tip_leaf=pos+direction*length*.58
     middle=pos+Vector((0,0,.018))
     vertices=[base,middle-side*width,middle+side*width,tip_leaf]
     faces=[(0,1,3),(0,3,2),(3,1,0),(2,3,0)]
     offset=len(foliage_vertices)
     foliage_vertices.extend(tuple(v) for v in vertices)
     foliage_faces.extend(tuple(offset+i for i in face) for face in faces)
  # Batch foliage into one mesh instead of thousands of Blender objects.
  # This keeps identical vertices/material and visual silhouette while reducing build overhead.
  foliage_mesh=bpy.data.meshes.new("FoliageBatchMesh")
  foliage_mesh.from_pydata(foliage_vertices,[],foliage_faces)
  foliage_mesh.materials.append(leaf);foliage_mesh.update()
  foliage_object=bpy.data.objects.new("FoliageBatch",foliage_mesh)
  scene.collection.objects.link(foliage_object)
  # Join meshes before GLB export to avoid thousands of draw calls.
  meshes=[o for o in scene.objects if o.type=="MESH"]
  bpy.ops.object.select_all(action="DESELECT")
  for ob in meshes:ob.select_set(True)
  bpy.context.view_layer.objects.active=meshes[0];bpy.ops.object.convert(target="MESH")
  bpy.ops.object.join()
  triangle_count=sum(len(poly.vertices)-2 for poly in bpy.context.object.data.polygons)
  candidate=out/f"{species}-{lod}.glb"
  bpy.ops.export_scene.gltf(filepath=str(candidate),export_format="GLB",use_selection=True)
  assert candidate.stat().st_size>2000
  results.append({"name":species,"lod":lod,"file":candidate.name,"bytes":candidate.stat().st_size,"triangles":triangle_count})
(out/"tree-manifest.json").write_text(json.dumps({"approved":False,"registryMutation":False,"source":"licensed-pbr-branching-tree-candidate" if pbr_manifest else "procedural-branching-tree","pbrSourceUrl":pbr_manifest.get("sourceUrl") if pbr_manifest else None,"pbrLicense":pbr_manifest.get("license") if pbr_manifest else None,"models":results},indent=2))
assert len(results)==6
print("PASS: six unapproved branching-tree GLBs")
