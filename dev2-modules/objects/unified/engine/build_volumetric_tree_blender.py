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
# Leaf blades and conifer needle sprays are actual meshes, not billboard cards or ico-sphere blobs.
# Batch all leaf/needle geometry per material to avoid hundreds of Blender object operators.
leaf_batches=[{"vertices":[],"faces":[]} for _ in foliage]
def leaf_blade(center,forward,side,length,breadth,material_index,needle=False):
 f=Vector(forward).normalized();s=Vector(side).normalized()
 center=Vector(center)
 tip=center+f*length
 # Taper both ends: the previous rectangular kite looked like a paper square.
 # The bent center ridge gives each blade visible 3D curvature.
 left=center+f*(length*.42)+s*breadth
 right=center+f*(length*.42)-s*breadth
 mid=center+f*(length*.52)+Vector((0,0,length*.12))
 batch=leaf_batches[material_index%len(foliage)]
 if needle:
  # Two triangular faces per thin, bent needle, instead of four broadleaf faces.
  # Reinvest the saved triangles in more independent needle directions.
  offset=len(batch["vertices"])
  ridge=center+f*(length*.52)+Vector((0,0,length*.08))
  batch["vertices"].extend([tuple(center),tuple(center+f*(length*.45)+s*breadth),tuple(ridge),tuple(tip)])
  batch["faces"].extend([(offset,offset+1,offset+2),(offset+1,offset+3,offset+2)])
  return
 offset=len(batch["vertices"])
 batch["vertices"].extend([tuple(center),tuple(left),tuple(mid),tuple(right),tuple(tip)])
 batch["faces"].extend([(offset,offset+1,offset+2),(offset,offset+2,offset+3),
                        (offset+1,offset+4,offset+2),(offset+2,offset+4,offset+3)])
def flush_leaves():
 for index,batch in enumerate(leaf_batches):
  if not batch["faces"]:continue
  mesh=bpy.data.meshes.new("VolumetricLeafMesh_%d"%index)
  mesh.from_pydata(batch["vertices"],[],batch["faces"])
  mesh.update()
  obj=bpy.data.objects.new("VolumetricLeafBatch_%d"%index,mesh)
  bpy.context.collection.objects.link(obj)
  mesh.materials.append(foliage[index])
# Trunk height is preserved by the final measured-dimension normalization.
for j in range(10):
 z0=height*j/10;z1=height*(j+1)/10
 tapered((0,0,z0),(0,0,z1),diameter*.5*(1-.82*j/10),diameter*.5*(1-.82*(j+1)/10),bark,10)
# Stagger branch origins, elevations and azimuths to avoid horizontal ring shelves.
tiers=12 if args.species=="conifer" else 9
for tier in range(tiers):
 t=(tier+rng.uniform(.10,.90))/tiers
 z=clear+(height-clear)*t
 envelope=max(.22,(1-t)**.72) if args.species=="conifer" else max(.16,math.sin(math.pi*(.08+.85*t)))**.82
 reach=width*.5*envelope
 count=5 if args.species=="conifer" else 7
 phase=rng.uniform(0,2*math.pi)
 for k in range(count):
  # Phyllotactic spiral avoids stacked five-spoke branch rings while keeping mesh budget fixed.
  angle=(tier*count+k)*2.399963229728653+phase*.12+rng.uniform(-.14,.14) if args.species=="conifer" else phase+2*math.pi*(k+rng.uniform(-.44,.44))/count
  # Per-branch crown reach, rather than one tier-wide ring radius, avoids
  # the artificial conifer shelf outline and broadleaf spherical bands.
  # No extra meshes or triangles are introduced by this variation.
  branch_len=reach*rng.uniform(.49,1.13) if args.species=="conifer" else reach*rng.uniform(.45,1.16)
  direction=Vector((math.cos(angle),math.sin(angle),0))
  origin=Vector((0,0,z+rng.uniform(-.72,.72) if args.species=="conifer" else z+rng.uniform(-.32,.32)))
  # Conifer limbs droop slightly, broadleaf limbs climb toward the canopy.
  # Per-limb vertical variation breaks the repetitive horizontal conifer shelf silhouette.
  # Preserve crown dimensions and triangle budget; never imply this is a photoreal pass.
  lift=branch_len*(rng.uniform(-.29,.09) if args.species=="conifer" else rng.uniform(.12,.37))
  tip=origin+direction*branch_len+Vector((0,0,lift))
  tapered(origin,tip,diameter*.13*(1-.65*t),.006,bark,6)
  side=Vector((-direction.y,direction.x,0))
  for q in range(3):
   # Jitter each twig attachment independently to avoid regularly spaced tufts.
   # Keep exactly three twig origins per branch to preserve the triangle budget.
   at=min(.94,max(.12,(q+rng.uniform(.05,1.10))/3.8))
   p=origin.lerp(tip,at)
   for sign in (-1,1):
    end=p+direction*branch_len*rng.uniform(.10,.28)+side*sign*branch_len*rng.uniform(.20,.39)+Vector((0,0,branch_len*rng.uniform(-.16,.20)))
    tapered(p,end,.015,.002,bark,5)
    twig=(end-p).normalized()
    if args.species=="conifer":
     # Multiple needle clusters along every twig, with radial 3D orientations.
     for n in range(4):
      # Spread needle sprays from trunk-side to twig tip, not only the distal twig segment.
      # Same number of leaf blades/triangles; higher canopy occupancy around exposed trunk.
      # Distribute the same eight slender, needle-like meshes as a 3D tuft around the limb.
      # The former two opposing planar sprays left the trunk visibly exposed.
      azimuth_base=n*2.399963229728653
      for j in range(2):
       azimuth=azimuth_base+j*math.pi+rng.uniform(-.22,.22)
       lateral=(side*math.cos(azimuth)+Vector((0,0,math.sin(azimuth)))).normalized()
       center=origin.lerp(end,(n+.75)/4.7)+lateral*branch_len*.085
       for split in (-1,1):
        spoke=(lateral+twig*split*.48+Vector((0,0,split*.20))).normalized()
        leaf_blade(center+spoke*branch_len*.025,(twig*.35+spoke*.90).normalized(),spoke.cross(twig)+direction*.20,
                   max(.12,branch_len*.19),max(.022,branch_len*.026),(tier+k+n+j+split)%3,needle=True)
    if args.species!="conifer":
     # Crown-volume clusters: each twig carries a three-dimensional leaf rosette,
     # not six nearly collinear blades on a single twig. No additional triangles.
     cluster=p.lerp(end,rng.uniform(.70,.95))
     for n in range(6):
      golden=n*2.399963229728653+rng.uniform(-.20,.20)
      elevation=rng.uniform(-.65,.80)
      radial=(side*math.cos(golden)+direction*math.sin(golden)+Vector((0,0,elevation))).normalized()
      center=cluster+radial*branch_len*rng.uniform(.07,.16)
      direction_leaf=(radial*.85+twig*.22).normalized()
      leaf_blade(center,direction_leaf,side.cross(direction_leaf)+Vector((0,0,.18)),
                 max(.12,branch_len*rng.uniform(.12,.19)),
                 max(.035,branch_len*rng.uniform(.035,.065)),(tier+k+n)%3)
  # Add main-limb needle coverage once per branch (not once per twig).
  # 12 tiers * 5 branches * 2 blades * 4 triangles = 480 triangles.
  if args.species=="conifer":
   for needle in range(2):
    center=origin.lerp(tip,(needle+.65)/2.8)
    lateral=side*(1 if needle==0 else -1)
    for split in (-1,1):
     spoke=(lateral+Vector((0,0,split*.32))).normalized()
     leaf_blade(center+spoke*branch_len*.025,direction*.45+spoke*.75+Vector((0,0,.25)),
                spoke.cross(direction+Vector((0,0,.2))),
                max(.14,branch_len*.20),max(.021,branch_len*.025),(tier+k+needle+split)%3,needle=True)
flush_leaves()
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
 "pbrEvidence":pbr_evidence,"cyclesEvidence":None,
 "qualityBlockers":([] if pbr_evidence and pbr_evidence.get("pbrVerified") is True else ["NO_LICENSED_PHOTO_PBR"])+["NO_CYCLES_VISUAL_REVIEW","NO_MOBILE_PERFORMANCE_TEST","NO_INDIVIDUAL_VIEWER_REVIEW"],
 "geometryMethod":"staggered tapered branching, randomized vertical limb angles, varied branch reach and twig attachments, batched individual 3D leaf blades / radial conifer needle sprays; no alpha cards",
 "model":glb.name}
(out/(args.species+"-near-prototype.json")).write_text(json.dumps(metadata,indent=2))
print(json.dumps(metadata))
