"""Unapproved guardrail geometry candidate. Never edits registry or 2D map.
Usage: blender -b -t 2 --python build_guardrail_candidate_blender.py -- OUTPUT_DIR [road_points.json]
Input: {"points":[[x,y,z],...]}, with 2+ points in metres.
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if not args: raise SystemExit("OUTPUT_DIR required")
out=Path(args[0]).resolve();out.mkdir(parents=True,exist_ok=True)
points=json.loads(Path(args[1]).read_text(encoding="utf-8"))["points"] if len(args)>1 else [[-4,0,0],[-2,0.25,0.05],[0,0.8,0.25],[2,1.55,0.6],[4,2.65,0.9]]
if not isinstance(points,list) or len(points)<2 or len(points)>256: raise ValueError("2..256 road points required")
if any(not isinstance(p,(list,tuple)) or len(p)!=3 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in p) for p in points): raise ValueError("finite numeric XYZ required")
pts=[Vector(p) for p in points]
if any((b-a).length<0.01 for a,b in zip(pts,pts[1:])): raise ValueError("duplicate road point")
bpy.ops.wm.read_factory_settings(use_empty=True)
# Optional licensed PBR bundle: argv[2] directory containing manifest.json and maps.
pbr_dir=Path(args[2]).resolve() if len(args)>2 else None
pbr_manifest=None
if pbr_dir:
 pbr_manifest=json.loads((pbr_dir/"manifest.json").read_text(encoding="utf-8"))
 if pbr_manifest.get("license") not in ("CC0-1.0","CC-BY-4.0"):
  raise ValueError("PBR_LICENSE_NOT_ACCEPTED")
 if not pbr_manifest.get("sourceUrl") or not pbr_manifest.get("attribution"):
  raise ValueError("PBR_PROVENANCE_MISSING")
 for kind in ("wood","stone","iron"):
  maps=pbr_manifest.get("materials",{}).get(kind,{})
  for channel in ("baseColor","normal","roughness"):
   name=maps.get(channel)
   if not isinstance(name,str) or Path(name).name!=name or not (pbr_dir/name).is_file():
    raise ValueError("PBR_MAP_MISSING_OR_UNSAFE: "+kind+"/"+channel)

# Deterministic UV texture evidence; generated patterns are NOT photographic PBR.
# Keep sourceMode candidate and approval gates closed until licensed photos pass review.
def texture_image(name,kind,size=256):
 image=bpy.data.images.new(name,width=size,height=size,alpha=True)
 pixels=[]
 for y in range(size):
  v=y/size
  for x in range(size):
   u=x/size
   # Multi-octave deterministic value noise avoids periodic diagonal stripes.
   def hash2(ix,iy):
    z=math.sin(ix*127.1+iy*311.7)*43758.5453123
    return (z-math.floor(z))*2-1
   def noise(px,py):
    ix=math.floor(px);iy=math.floor(py);fx=px-ix;fy=py-iy
    fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
    a=hash2(ix,iy)*(1-fx)+hash2(ix+1,iy)*fx
    b=hash2(ix,iy+1)*(1-fx)+hash2(ix+1,iy+1)*fx
    return a*(1-fy)+b*fy
   if kind=="wood":
    warp=0.045*noise(u*3,v*5)+0.015*noise(u*13,v*8)
    # Longitudinal, non-repeating grain with knots and localized variation.
    g=noise((u+warp)*38,v*2.5)
    fine=noise((u+warp)*135,v*3)
    knot=noise(u*7,v*11)
    n=0.10*g+0.035*fine+0.075*knot+0.03*noise(u*2,v*2)
    rgb=(0.29+n,0.17+n*0.67,0.085+n*0.40)
   elif kind=="stone":
    n=0.13*noise(u*18,v*23)+0.055*noise(u*53,v*43)
    rgb=(0.40+n,0.39+n,0.36+n)
   else:
    n=0.045*noise(u*28,v*31)
    rgb=(0.27+n,0.29+n,0.31+n)
   pixels.extend((*(max(0.015,min(0.95,z)) for z in rgb),1.0))
 image.pixels[:]=pixels
 image.pack()
 return image
def material(name,color,metal,rough,kind):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links
 bs=nodes.get("Principled BSDF")
 bs.inputs["Base Color"].default_value=(*color,1)
 bs.inputs["Metallic"].default_value=metal;bs.inputs["Roughness"].default_value=rough
 tex=nodes.new("ShaderNodeTexImage");tex.name="UV pattern candidate - NOT photographic";tex.image=texture_image(kind+"_candidate_uv",kind)
 links.new(tex.outputs["Color"],bs.inputs["Base Color"])
 if pbr_manifest:
  maps=pbr_manifest["materials"][kind]
  def load_map(channel):
   img=bpy.data.images.load(str(pbr_dir/maps[channel]),check_existing=True)
   img.pack()
   if channel!="baseColor": img.colorspace_settings.name="Non-Color"
   node=nodes.new("ShaderNodeTexImage");node.name=kind+" "+channel+" licensed";node.image=img
   return node
  licensed_color=load_map("baseColor")
  links.new(licensed_color.outputs["Color"],bs.inputs["Base Color"])
  rough_map=load_map("roughness")
  links.new(rough_map.outputs["Color"],bs.inputs["Roughness"])
  normal_map=load_map("normal")
  normal_node=nodes.new("ShaderNodeNormalMap");normal_node.inputs["Strength"].default_value=0.65
  links.new(normal_map.outputs["Color"],normal_node.inputs["Color"])
  links.new(normal_node.outputs["Normal"],bs.inputs["Normal"])
 return m
wood=material("weathered oak - UV pattern candidate",(0.24,0.14,0.075),0,0.83,"wood")
iron=material("dark galvanized iron - UV pattern candidate",(0.22,0.24,0.25),0.75,0.44,"iron")
stone=material("stone footings - UV pattern candidate",(0.34,0.33,0.30),0,0.9,"stone")
def beam(name,a,b,radius,mat,vertices=8):
 d=b-a
 if d.length<0.01:return
 mid=(a+b)/2
 if mat==wood:
  # Square timber rather than round pipe; bevels retain a readable timber silhouette.
  bpy.ops.mesh.primitive_cube_add(size=1,location=mid)
  ob=bpy.context.object
  ob.dimensions=(radius*2,radius*2,d.length)
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 else:
  bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=d.length,location=mid)
  ob=bpy.context.object
 ob.name=name;ob.rotation_euler=d.to_track_quat("Z","Y").to_euler()
 ob.data.materials.append(mat)
 bevel=ob.modifiers.new("subtle edge wear","BEVEL");bevel.width=min(radius*0.2,0.014);bevel.segments=2
 ob.modifiers.new("weighted normals","WEIGHTED_NORMAL")
 return ob
# Each segment uses the true 3D tangent: curvature and elevation are preserved.
for i,(a,b) in enumerate(zip(pts,pts[1:])):
 for height in (0.54,1.02):
  beam("continuous rail %02d height %.2f"%(i,height),a+Vector((0,0,height)),b+Vector((0,0,height)),0.067,wood,10)
 for t in (0,1) if i==0 else (1,):
  p=a.lerp(b,t)
  beam("post %02d %d"%(i,t),p+Vector((0,0,0.16)),p+Vector((0,0,1.17)),0.088,wood,10)
  beam("iron cap %02d %d"%(i,t),p+Vector((0,0,1.15)),p+Vector((0,0,1.21)),0.105,iron,12)
  beam("stone foundation %02d %d"%(i,t),p+Vector((0,0,-0.03)),p+Vector((0,0,0.20)),0.17,stone,10)
  # Visible steel fasteners at each rail/post intersection, with separate mesh.
  for rail_height in (0.54,1.02):
   bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=0.024,depth=0.014,
       location=p+Vector((0,-0.101,rail_height)))
   fastener=bpy.context.object
   fastener.name="hex bolt %02d %d %.2f"%(i,t,rail_height)
   fastener.rotation_euler=(math.pi/2,0,0)
   fastener.data.materials.append(iron)
# Candidate only; never set approved or publicationAllowed.
bpy.ops.export_scene.gltf(filepath=str(out/"guardrail-curved-candidate.glb"),export_format="GLB")
(out/"guardrail-curved-candidate.json").write_text(json.dumps({
 "objectId":"FIELD_GUARDRAIL_001","sourceMode":"procedural_geometry_candidate",
 "approvalRequired":True,"registrationReady":False,"publicationAllowed":False,
 "roadPointsM":[list(p) for p in points],"textureEvidence":"licensed external PBR maps" if pbr_manifest else "deterministic UV patterns, NOT photographic PBR",
 "pbrSourceUrl":pbr_manifest.get("sourceUrl") if pbr_manifest else None,
 "pbrLicense":pbr_manifest.get("license") if pbr_manifest else None, "reviewRequired":[
 "individual GLB geometry and visual review","photographic PBR textures and licenses",
 "road slope and curvature joins","collision and LOD mobile performance",
 "no 2D placement until approved"]},ensure_ascii=False,indent=2),encoding="utf-8")
print("UNAPPROVED_GUARDRAIL_CANDIDATE",out)
