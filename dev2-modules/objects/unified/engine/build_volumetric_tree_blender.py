#!/usr/bin/env python3
"""Independent near-only volumetric tree prototypes. NEVER promotes registry assets."""
import argparse, json, math, random, sys
from pathlib import Path
import bpy
from mathutils import Vector

parser=argparse.ArgumentParser()
parser.add_argument("--output",required=True)
parser.add_argument("--pbr-dir",type=Path)
parser.add_argument("--species",choices=("broadleaf","conifer"),required=True)
parser.add_argument("--height",type=float)
parser.add_argument("--crown-width",type=float)
parser.add_argument("--trunk-diameter",type=float)
parser.add_argument("--clear-stem",type=float)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
defaults={"broadleaf":(12.,8.,.55,3.),"conifer":(16.,5.5,.45,2.)}
values=[v if v is not None else defaults[args.species][i] for i,v in enumerate((args.height,args.crown_width,args.trunk_diameter,args.clear_stem))]
height,width,diameter,clear=values
if not all(math.isfinite(v) and v>0 for v in values) or clear>=height or diameter>=width or width>height*1.5:
 raise ValueError("INVALID_TREE_DIMENSIONS")
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(7203 if args.species=="broadleaf" else 7211)
def mat(name,color,roughness):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF")
 bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=roughness
 return m
bark=mat("Bark_PROTOTYPE_NO_PHOTO_PBR",(.22,.12,.07),.88)
foliage=[mat("Foliage_VOL_%d"%i,c,.75) for i,c in enumerate(((.065,.20,.035),(.11,.27,.055),(.15,.32,.07)))]
pbr_evidence=None
if args.pbr_dir is not None:
 sys.path.insert(0,str(Path.cwd()/"qa"))
 from tree_pbr_sources import validate_bundle
 pbr_evidence=validate_bundle(args.pbr_dir)
 for source in pbr_evidence["sources"]:
  surface=source["surface"]
  materials=[bark] if surface=="bark" else foliage
  for material in materials:
   nodes=material.node_tree.nodes
   links=material.node_tree.links
   bs=nodes.get("Principled BSDF")
   coords=nodes.new("ShaderNodeTexCoord")
   for channel in ("baseColor","normal","roughness"):
    entry=source["textures"][channel]
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=bpy.data.images.load(str((args.pbr_dir/entry["file"]).resolve()),check_existing=True)
    texture.image.pack()
    links.new(coords.outputs["Generated"],texture.inputs["Vector"])
    if channel=="baseColor":
     links.new(texture.outputs["Color"],bs.inputs["Base Color"])
    elif channel=="roughness":
     texture.image.colorspace_settings.name="Non-Color"
     links.new(texture.outputs["Color"],bs.inputs["Roughness"])
    else:
     texture.image.colorspace_settings.name="Non-Color"
     normal=nodes.new("ShaderNodeNormalMap")
     links.new(texture.outputs["Color"],normal.inputs["Color"])
     links.new(normal.outputs["Normal"],bs.inputs["Normal"])
def tapered(a,b,r1,r2,material,sides=7):
 delta=Vector(b)-Vector(a)
 if delta.length<.001:return
 bpy.ops.mesh.primitive_cone_add(vertices=sides,radius1=r1,radius2=r2,depth=delta.length,location=(Vector(a)+Vector(b))*.5)
 o=bpy.context.object;o.rotation_euler=delta.to_track_quat("Z","Y").to_euler();o.data.materials.append(material)
def blob(center,radii,material,subdiv=1):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv,radius=1,location=center)
 o=bpy.context.object;o.scale=radii;o.data.materials.append(material)
# Segment trunk with taper; branch levels depend on species and available crown height.
for j in range(10):
 z0=height*j/10;z1=height*(j+1)/10
 tapered((0,0,z0),(0,0,z1),diameter*.5*(1-.82*j/10),diameter*.5*(1-.82*(j+1)/10),bark,10)
# Non-periodic crown: stratified jitter avoids the artificial ring shelves.
tiers=10 if args.species=="conifer" else 7
for tier in range(tiers):
 t=(tier+rng.uniform(.20,.78))/tiers
 z=clear+(height-clear)*t
 envelope=(1-t)**.82 if args.species=="conifer" else max(.12,math.sin(math.pi*(.10+.84*t)))**.8
 reach=width*.5*envelope
 count=8 if args.species=="conifer" else 7
 phase=rng.uniform(0,2*math.pi)
 for k in range(count):
  angle=phase+2*math.pi*(k+rng.uniform(-.29,.29))/count
  branch_len=reach*rng.uniform(.65,1.02)
  direction=Vector((math.cos(angle),math.sin(angle),0))
  origin=Vector((0,0,z+rng.uniform(-.16,.16)))
  tip=origin+direction*branch_len+Vector((0,0,branch_len*(.08 if args.species=="conifer" else .22)))
  tapered(origin,tip,diameter*.15*(1-.55*t),.008,bark,6)
  side=Vector((-direction.y,direction.x,0))
  for q in range(3 if args.species=="conifer" else 3):
   at=(q+rng.uniform(.55,.95))/(4 if args.species=="conifer" else 5)
   p=origin.lerp(tip,at)
   for sign in (-1,1):
    end=p+direction*branch_len*rng.uniform(.10,.21)+side*sign*branch_len*rng.uniform(.15,.28)+Vector((0,0,branch_len*rng.uniform(.02,.16)))
    tapered(p,end,.018,.003,bark,5)
    if args.species=="conifer":
     # Directional needle sprays, not chunky icosphere shelves or alpha cards.
     # A narrow 3D tapered shoot follows each twig and keeps the near LOD inexpensive.
     for n in range(1):
      pos=p.lerp(end,.40+.20*n)
      direction=(end-p).normalized()
      shoot_len=max(.10,branch_len*.26)
      shoot_tip=pos+direction*shoot_len+Vector((0,0,shoot_len*.16))
      tapered(pos,shoot_tip,max(.018,branch_len*.035),.001,foliage[(tier+k+n)%3],5)
    else:
     # Small irregular terminal leaf clusters rather than giant crown polyhedra.
     for n in range(2):
      pos=p.lerp(end,.62+.18*n)+Vector((rng.uniform(-.04,.04),rng.uniform(-.04,.04),rng.uniform(-.03,.03)))
      blob(pos,(branch_len*.105,branch_len*.08,branch_len*.065),foliage[(tier+k+n)%3],1)
# Join for reduced draw calls. Prototype retains explicit fail-closed quality metadata.
bpy.ops.object.select_all(action="DESELECT")
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
obj=bpy.context.object
bpy.context.view_layer.update()
# Normalize measured geometry to requested real-world dimensions; preserve zero-ground.
pre=[obj.matrix_world @ Vector(v) for v in obj.bound_box]
z0=min(v.z for v in pre);z1=max(v.z for v in pre)
x0=min(v.x for v in pre);x1=max(v.x for v in pre)
y0=min(v.y for v in pre);y1=max(v.y for v in pre)
span=max(x1-x0,y1-y0)
assert span>0 and z1>z0
xy=width/span
zz=height/(z1-z0)
for v in obj.data.vertices:
 v.co.x*=xy
 v.co.y*=xy
 v.co.z=(v.co.z-z0)*zz
obj.data.update()
bpy.context.view_layer.update()
bounds=[obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
mins=[min(v[i] for v in bounds) for i in range(3)]
maxs=[max(v[i] for v in bounds) for i in range(3)]
# Width is a requested canopy envelope; actual bound is recorded, not silently asserted.
triangles=sum(len(p.vertices)-2 for p in obj.data.polygons)
glb=out/(args.species+"-near-prototype.glb")
bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True)
metadata={"species":args.species,"dimensions":{"species":args.species,"height_m":height,"crown_width_m":width,"trunk_diameter_m":diameter,"clear_stem_m":clear},
 "measuredBoundsM":{"height":maxs[2]-mins[2],"width":max(maxs[0]-mins[0],maxs[1]-mins[1])},
 "triangles":triangles,"approved":False,"registryMutation":False,"photorealismVerified":False,
 "pbrEvidence":pbr_evidence,"cyclesEvidence":None,"qualityBlockers":([] if pbr_evidence else ["NO_LICENSED_PHOTO_PBR"])+["NO_CYCLES_VISUAL_REVIEW","NO_MOBILE_PERFORMANCE_TEST","NO_INDIVIDUAL_VIEWER_REVIEW"],
 "geometryMethod":"hierarchical tapered branches and volumetric icosphere foliage; no alpha leaf cards",
 "model":glb.name}
(out/(args.species+"-near-prototype.json")).write_text(json.dumps(metadata,indent=2))
print(json.dumps(metadata))
