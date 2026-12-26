"""Synthetic geometry-only test: no candidate/evidence produced for registry."""
import ast, json, math, random, tempfile
from pathlib import Path
import bpy
from mathutils import Vector, noise
source=Path(__file__).with_name('build_nature_blender.py')
tree=ast.parse(source.read_text())
names={'field','mesh','principled','texture','photo','grid','terrain_point','surface','leafy_shrub'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(source),'exec'))
recipes=json.loads(source.with_name('recipes.json').read_text())['items']
keys={'cliff','cobblestone','forestfloor','ice','lava','mud','sand','snow','snowmountain','wasteland'}
for r in recipes:
 if r['key'] not in keys:continue
 sample=lambda u,v:.12*math.sin(6*u)*math.cos(5*v)
 zs=[terrain_point(r,sample,i/64,j/64)[2] for i in range(65) for j in range(65)]
 assert all(math.isfinite(z) for z in zs) and max(zs)-min(zs)>.01
 assert max(abs(terrain_point(r,sample,u,v)[2]) for i in range(65) for t in (i/64,) for u,v in ((0,t),(1,t),(t,0),(t,1)))<1e-6, r['key']
 bpy.ops.wm.read_factory_settings(use_empty=True)
 mat,_=principled('SyntheticGeometryOnly',(.4,.4,.4))
 ob=surface(r,sample,mat,64)
 assert len(ob.data.polygons)==4096 and len(ob.data.vertices)==4225
 print('TERRAIN_GEOMETRY_OK',r['key'],round(min(zs),3),round(max(zs),3),flush=True)
with tempfile.TemporaryDirectory() as d:
 folder=Path(d)
 # deliberately unrelated synthetic maps; not a production material or asset
 for name,p in [('color',(.3,.5,.2,1)),('normal',(.5,.5,1,1)),('roughness',(.7,.7,.7,1)),('opacity',(1,1,1,1))]:
  im=bpy.data.images.new(name,width=32,height=32)
  im.pixels[:]=p*1024; im.filepath_raw=str(folder/(name+'.jpg'));im.file_format='JPEG';im.save()
 tris=[];bounds=[]
 for fraction in (1.,.45,.13):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat=photo(folder,'SyntheticOnly')
  leafy_shrub(mat,folder,fraction)
  objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
  tri=sum(len(poly.vertices)-2 for o in objects for poly in o.data.polygons);tris.append(tri)
  coords=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
  bounds.append([max(v[k] for v in coords)-min(v[k] for v in coords) for k in range(3)])
  print('SHRUB_GEOMETRY_OK',fraction,tri,bounds[-1],flush=True)
 assert tris[0]>tris[1]>tris[2]>0 and tris[0]<=40000 and tris[2]<=4000
 assert all(.8<=x/y<=1.2 for x,y in zip(bounds[2],bounds[0])),bounds
print('SYNTHETIC_GEOMETRY_TEST_PASS')
