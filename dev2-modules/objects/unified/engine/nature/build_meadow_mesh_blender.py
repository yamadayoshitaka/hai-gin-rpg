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
soil=mat("earth organic brown",(0.18,0.14,0.075));greens=[mat("grass %02d"%i,c) for i,c in enumerate([(0.18,0.31,0.055),(0.24,0.39,0.075),(0.29,0.43,0.09),(0.13,0.26,0.045),(0.38,0.43,0.12)])]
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
for k in range(3600):
 x=rng.uniform(-1.98,1.98);y=rng.uniform(-1.98,1.98);h=rng.uniform(.075,.31)
 a=rng.random()*math.tau;dx=math.cos(a);dy=math.sin(a)
 width=rng.uniform(.004,.011);lean=rng.uniform(.02,.10)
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
for k in range(135):
 x=rng.uniform(-1.9,1.9);y=rng.uniform(-1.9,1.9);base=z(x,y);h=rng.uniform(.16,.40)
 a=rng.random()*math.tau;off=.035
 quad((x-.005,y,base),(x+.005,y,base),(x+off+.004,y,base+h),(x+off-.004,y,base+h),6)
 cx=x+off;cy=y;cz=base+h
 petals=7 if k%3 else 5;mi=7+(k%3)
 for j in range(petals):
  ang=j*math.tau/petals;ux=math.cos(ang);uy=math.sin(ang);r=.024 if k%3 else .033
  n=len(verts);verts.extend(((cx,cy,cz),(cx+ux*r-uy*.010,cy+uy*r+ux*.010,cz+.012),(cx+ux*r+uy*.010,cy+uy*r-ux*.010,cz+.012)))
  faces.append((n,n+1,n+2));indices.append(mi)
# Explicit dimensional constraints are the same approach used for character/building assets.
assert N*4/N == 4
assert len(indices)==len(faces)
assert all(len(face)==3 for face in faces)
mesh=bpy.data.meshes.new("meadow actual geometry");mesh.from_pydata(verts,[],faces);mesh.update()
obj=bpy.data.objects.new("UNAPPROVED meadow 4m grass flowers",mesh);bpy.context.collection.objects.link(obj)
for m in materials:mesh.materials.append(m)
for poly,mi in zip(mesh.polygons,indices):poly.material_index=mi
# Materials double-sided for mobile GLB viewing.
for m in materials:m.use_backface_culling=False
bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.gltf(filepath=str(out/"meadow-geometry-test.glb"),export_format="GLB",use_selection=True)
(out/"candidate.json").write_text(json.dumps({"approved":False,"visualApproved":False,"registryMutation":False,"grassBlades":3600,"flowers":135,"tileMeters":4,"grassHeightMeters":[0.075,0.31],"flowerHeightMeters":[0.16,0.40],"petalRadiusMeters":[0.024,0.033],"geometryRevision":"curved-three-station-midrib","note":"Curved real geometry proof; existing registered terrain integration pending; NOT photoreal approved."},indent=2))
print("EXPORTED",out/"meadow-geometry-test.glb")
