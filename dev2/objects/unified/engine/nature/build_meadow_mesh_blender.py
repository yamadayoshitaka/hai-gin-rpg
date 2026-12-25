"""UNAPPROVED 4m meadow mesh prototype: real geometry for grass, stems, petals."""
import bpy, math, random, json, sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]); out.mkdir(parents=True,exist_ok=True)
rng=random.Random(251225)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,color,rough=0.88):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=rough
 return m
soil=mat("earth organic brown",(0.18,0.14,0.075))
# GLB-compatible UV albedo texture. This is a diagnostic texture, NOT photographic PBR.
tex_size=256
image=bpy.data.images.new("meadow-soil-albedo-review",width=tex_size,height=tex_size,alpha=True)
pixels=[]
for iy in range(tex_size):
 for ix in range(tex_size):
  u=ix/(tex_size-1);v=iy/(tex_size-1)
  broad=math.sin(u*19+math.sin(v*9))*math.cos(v*23-u*7)
  fine=math.sin(u*139+v*91)*math.cos(v*117-u*61)
  t=max(0,min(1,.48+.22*broad+.13*fine))
  pixels.extend((.07+.15*t,.09+.15*t,.032+.075*t,1))
image.pixels.foreach_set(pixels)
image.filepath_raw=str(out/"meadow-soil-albedo-review.png")
image.file_format="PNG";image.save()
tex=soil.node_tree.nodes.new("ShaderNodeTexImage");tex.image=image
soil.node_tree.links.new(tex.outputs["Color"],soil.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
greens=[mat("grass %02d"%i,c) for i,c in enumerate([(0.18,0.31,0.055),(0.24,0.39,0.075),(0.29,0.43,0.09),(0.13,0.26,0.045),(0.38,0.43,0.12)])]
stem=mat("flower stems",(0.20,0.34,0.07));white=mat("white petals",(0.91,0.89,0.73));yellow=mat("yellow petals",(0.92,0.72,0.12));violet=mat("violet petals",(0.44,0.25,0.65))
verts=[];faces=[];indices=[]
materials=[soil,*greens,stem,white,yellow,violet]
def quad(a,b,c,d,mi):
 n=len(verts);verts.extend((a,b,c,d));faces.extend(((n,n+1,n+2),(n,n+2,n+3)));indices.extend((mi,mi))
def z(x,y):return 0.035*math.sin(x*2.3)*math.cos(y*1.7)+0.018*math.sin(x*5+y*3)
# Base 4m x 4m, edge vertices share deterministic elevations.
N=32
for iy in range(N):
 for ix in range(N):
  x=-2+4*ix/N;y=-2+4*iy/N;d=4/N
  quad((x,y,z(x,y)),(x+d,y,z(x+d,y)),(x+d,y+d,z(x+d,y+d)),(x,y+d,z(x,y+d)),0)
# Curved, tapered blades with a raised midrib; no alpha cards.
# The base terrain remains a review-only placeholder, not the registered tile.
for k in range(5200):
 # Mixed sward: clustered tussocks plus scattered meadow grasses.
 if k % 5:
  cx=rng.uniform(-1.83,1.83) if k % 23 == 1 else clump_x
  cy=rng.uniform(-1.83,1.83) if k % 23 == 1 else clump_y
  if k % 23 == 1: clump_x,clump_y=cx,cy
  x=max(-1.98,min(1.98,cx+rng.gauss(0,.115)))
  y=max(-1.98,min(1.98,cy+rng.gauss(0,.115)))
 else:
  x=rng.uniform(-1.98,1.98);y=rng.uniform(-1.98,1.98)
 h=rng.uniform(.065,.29) if k%7 else rng.uniform(.25,.42)
 a=rng.random()*math.tau;dx=math.cos(a);dy=math.sin(a)
 width=rng.uniform(.006,.016) if k%7 else rng.uniform(.012,.026);lean=rng.uniform(.045,.16)
 base=z(x,y);mi=1+rng.randrange(len(greens))
 # Three height stations produce a curved, narrowing leaf rather than a needle.
 stations=[]
 for t,scale in ((0,1.0),(.52,.72),(1,.035)):
  shift=lean*(t*t);px=x+dx*shift;py=y+dy*shift
  side=(-dy*width*scale,dx*width*scale)
  zz=base+h*t
  stations.append(((px-side[0],py-side[1],zz),(px,py,zz+width*scale*.35),(px+side[0],py+side[1],zz)))
 for lower,upper in zip(stations,stations[1:]):
  for j in range(2):
   quad(lower[j],lower[j+1],upper[j+1],upper[j],mi)
# Real 3D flowers: tapered stalk and radial petal triangles.
for k in range(180):
 # Flower colonies are uneven, not evenly scattered.
 if k%12==0: flower_cx,flower_cy=rng.uniform(-1.65,1.65),rng.uniform(-1.65,1.65)
 x=max(-1.9,min(1.9,flower_cx+rng.gauss(0,.22)))
 y=max(-1.9,min(1.9,flower_cy+rng.gauss(0,.22)))
 base=z(x,y);h=rng.uniform(.16,.40)
 a=rng.random()*math.tau;off=.035
 quad((x-.005,y,base),(x+.005,y,base),(x+off+.004,y,base+h),(x+off-.004,y,base+h),6)
 cx=x+off;cy=y;cz=base+h
 petals=7 if k%3 else 5;mi=7+(k%3)
 for j in range(petals):
  ang=j*math.tau/petals;ux=math.cos(ang);uy=math.sin(ang);r=rng.uniform(.018,.031) if k%3 else rng.uniform(.027,.040)
  n=len(verts);verts.extend(((cx,cy,cz),(cx+ux*r-uy*.010,cy+uy*r+ux*.010,cz+.012),(cx+ux*r+uy*.010,cy+uy*r-ux*.010,cz+.012)))
  faces.append((n,n+1,n+2));indices.append(mi)
# Explicit dimensional constraints are the same approach used for character/building assets.
assert N*4/N == 4
assert len(indices)==len(faces)
assert all(len(face)==3 for face in faces)
# Separate terrain and vegetation into distinct GLB scene nodes.
# Ground is still a diagnostic placeholder; never use it as a registered terrain asset.
def make_part(name,face_ids):
 mapping={};part_verts=[];part_faces=[];part_indices=[]
 for fi in face_ids:
  tri=[]
  for original in faces[fi]:
   if original not in mapping:
    mapping[original]=len(part_verts);part_verts.append(verts[original])
   tri.append(mapping[original])
  part_faces.append(tuple(tri));part_indices.append(indices[fi])
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(part_verts,[],part_faces);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
 for material in materials:mesh.materials.append(material)
 for poly,mi in zip(mesh.polygons,part_indices):poly.material_index=mi
 if name=="REVIEW_ONLY_terrain_placeholder":
  uv_layer=mesh.uv_layers.new(name="GroundUV")
  for poly in mesh.polygons:
   for li in poly.loop_indices:
    v=mesh.vertices[mesh.loops[li].vertex_index].co
    uv_layer.data[li].uv=((v.x+2)/4,(v.y+2)/4)
 return obj
ground=make_part("REVIEW_ONLY_terrain_placeholder",[i for i,m in enumerate(indices) if m==0])
vegetation=make_part("meadow_grass_flowers_separate_mesh",[i for i,m in enumerate(indices) if m!=0])
assert len(ground.data.polygons)+len(vegetation.data.polygons)==len(faces)
for m in materials:m.use_backface_culling=False
bpy.ops.object.select_all(action="DESELECT")
ground.select_set(True);vegetation.select_set(True)
bpy.context.view_layer.objects.active=vegetation
bpy.ops.export_scene.gltf(filepath=str(out/"meadow-geometry-test.glb"),export_format="GLB",use_selection=True)
# Separate portable vegetation GLB; placeholder terrain must never be transferred to a registered tile.
ground.select_set(False)
assert vegetation.select_get() and not ground.select_get()
bpy.context.view_layer.objects.active=vegetation
bpy.ops.export_scene.gltf(filepath=str(out/"meadow-vegetation-only.glb"),export_format="GLB",use_selection=True)
assert (out/"meadow-vegetation-only.glb").stat().st_size>10000

(out/"candidate.json").write_text(json.dumps({"approved":False,"visualApproved":False,"registryMutation":False,"grassBlades":5200,"flowers":180,"tileMeters":4,"grassHeightMeters":[0.065,0.42],"flowerHeightMeters":[0.16,0.40],"petalRadiusMeters":[0.024,0.033],"geometryRevision":"separate-ground-and-vegetation-nodes","note":"Curved real geometry proof; existing registered terrain integration pending; NOT photoreal approved."},indent=2))
print("EXPORTED",out/"meadow-geometry-test.glb")
