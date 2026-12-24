#!/usr/bin/env python3
"""Unapproved procedural branching-tree candidates; independent of person rig and registry."""
import bpy, math, random, json, argparse, sys
from pathlib import Path
from mathutils import Vector
p=argparse.ArgumentParser()
p.add_argument("--output",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
results=[]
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
  # Keep exported GLB leaves green: procedural color links are not reliably exported.\n  # Noise/ramp remain review-only; the glTF PBR baseColorFactor is the mobile fallback.\n  leaf.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.10,.28,.055,1)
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
  levels={"near":9,"mid":6,"far":4}[lod]
  for j in range(levels):
   az=j*2.39996;z=height*(.23+.51*j/max(levels,1))
   radius=(1.65 if species=="broadleaf_tree" else 1.25)*(1-.45*j/levels)
   start=Vector((0,0,z));tip=Vector((math.cos(az)*radius,math.sin(az)*radius,z+(random.random()-.35)*.7))
   segment(start,tip,.11,.025,bark,7 if lod=="near" else 5)
   twigs={"near":5,"mid":3,"far":2}[lod]
   for k in range(twigs):
    t=(k+.55)/(twigs+.5);origin=start.lerp(tip,t)
    tangent=Vector((math.cos(az+(k%2-.5)*.85),math.sin(az+(k%2-.5)*.85),.35))
    endpoint=origin+tangent*(.35+.3*random.random())
    if lod=="near":segment(origin,endpoint,.025,.006,bark,5)
    # Leaf clusters are small pointed leaf-like ellipsoids rather than one crown sphere.
    leaf_count={"near":7,"mid":4,"far":2}[lod]
    for n in range(leaf_count):
     pos=endpoint+Vector((random.uniform(-.32,.32),random.uniform(-.32,.32),random.uniform(-.26,.3)))
     # Thin, tapered foliage blades instead of chunky icosphere fruit-like clusters.
     # Two sided folded leaves preserve a readable silhouette in the exported GLB.
     direction=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-.25,.9))).normalized()
     side=direction.cross(Vector((0,0,1)))
     if side.length<.05:side=direction.cross(Vector((0,1,0)))
     side.normalize()
     length=(.29 if species=="conifer_tree" else .23)*random.uniform(.75,1.25)
     width=(.045 if species=="conifer_tree" else .085)*random.uniform(.8,1.2)
     base=pos-direction*length*.42
     tip=pos+direction*length*.58
     middle=pos+Vector((0,0,.018))
     vertices=[base, middle-side*width, middle+side*width, tip]
     faces=[(0,1,3),(0,3,2),(3,1,0),(2,3,0)]
     mesh=bpy.data.meshes.new("FoliageBladeMesh")
     mesh.from_pydata([tuple(v) for v in vertices],[],faces)
     mesh.materials.append(leaf);mesh.update()
     ob=bpy.data.objects.new("FoliageBlade",mesh)
     scene.collection.objects.link(ob)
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
(out/"tree-manifest.json").write_text(json.dumps({"approved":False,"registryMutation":False,"source":"procedural-branching-tree","models":results},indent=2))
assert len(results)==6
print("PASS: six unapproved branching-tree GLBs")
