"""Synthetic geometry-only test: no candidate/evidence produced for registry."""
import ast, json, math, random, tempfile
from pathlib import Path
import bpy
from mathutils import Vector, noise
source=Path(__file__).with_name('build_nature_blender.py')
tree=ast.parse(source.read_text())
names={'field','mesh','principled','texture','photo','grid','terrain_point','surface','leafy_shrub','mountain_rock_faces','photo_alpha_atlas','fallen_leaf_litter','lava_emission'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(source),'exec'))
recipes=json.loads(source.with_name('recipes.json').read_text())['items']
keys={'cliff','cobblestone','forestfloor','ice','lava','mud','sand','snow','snowmountain','wasteland'}
for r in recipes:
 if r['key'] not in keys:continue
 sample=lambda u,v:.12*math.sin(6*u)*math.cos(5*v)
 zs=[terrain_point(r,sample,i/64,j/64)[2] for i in range(65) for j in range(65)]
 assert all(math.isfinite(z) for z in zs) and max(zs)-min(zs)>.01
 assert max(abs(terrain_point(r,sample,u,v)[2]) for i in range(65) for t in (i/64,) for u,v in ((0,t),(1,t),(t,0),(t,1)))<1e-6, r['key']
 if r['shape']=='ground':
  # Exact 4m boundary at all tested subdivision levels, including mixed LOD;
  # tangent flattening prevents a visible ridge when two tiles are adjacent.
  for n in (16,40,96):
   for i in range(n+1):
    t=i/n
    for u,v,expected_x,expected_y in ((0,t,-2,4*t-2),(1,t,2,4*t-2),(t,0,4*t-2,-2),(t,1,4*t-2,2)):
     x,y,z=terrain_point(r,sample,u,v)
     assert max(abs(x-expected_x),abs(y-expected_y),abs(z))<1e-6,(r['key'],n,u,v)
   for t in (.1,.3,.5,.7,.9):
    assert abs(terrain_point(r,sample,1e-5,t)[2])<1e-6
   assert terrain_point(r,sample,1,.5)[0] == terrain_point(r,sample,0,.5)[0]+4
  print('SQUARE_CELL_MIXED_LOD_EDGE_OK',r['key'],flush=True)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 mat,_=principled('SyntheticGeometryOnly',(.4,.4,.4))
 ob=surface(r,sample,mat,64)
 assert len(ob.data.polygons)==4096 and len(ob.data.vertices)==4225
 if r['key']=='cliff':
  # The along-slope UV extent must exceed the flat projection on the cliff.
  assert max(r.uv.y for r in ob.data.uv_layers.active.data)>2.4
  print('CLIFF_ARCLENGTH_UV_OK',flush=True)
 if r['key']=='snowmountain':
  rock,_=principled('SyntheticRockOnly',(.3,.3,.3))
  count=mountain_rock_faces(ob,rock)
  assert 0<count<len(ob.data.polygons)
  print('MOUNTAIN_MATERIAL_SPLIT_OK',count,flush=True)
 print('TERRAIN_GEOMETRY_OK',r['key'],round(min(zs),3),round(max(zs),3),flush=True)
with tempfile.TemporaryDirectory() as d:
 folder=Path(d)
 # deliberately unrelated synthetic maps; not a production material or asset
 for name,p in [('color',(.3,.5,.2,1)),('normal',(.5,.5,1,1)),('roughness',(.7,.7,.7,1)),('opacity',(1,1,1,1))]:
  im=bpy.data.images.new(name,width=64,height=64)
  im.pixels[:]=p*4096; im.filepath_raw=str(folder/(name+'.jpg'));im.file_format='JPEG';im.save()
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
 # Separate synthetic alpha grid: verifies the geometry path only, not photo quality.
 bpy.ops.wm.read_factory_settings(use_empty=True)
 im=bpy.data.images.new('SyntheticLeafMask',width=64,height=64)
 pixels=[]
 for y in range(64):
  for x in range(64):
   z=1. if 3<=x%16<=12 and 3<=y%16<=12 else 0.
   pixels.extend((z,z,z,1.))
 im.pixels[:]=pixels;im.filepath_raw=str(folder/'opacity.jpg');im.file_format='JPEG';im.save()
 leaftris=[]
 r=next(r for r in recipes if r['key']=='forestfloor')
 for fraction,n in ((1.,96),(.45,40),(.13,16)):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat,_=principled('SyntheticSoil',(.4,.4,.4))
  terrain=surface(r,lambda u,v:0.,mat,n)
  leaves=fallen_leaf_litter(terrain,folder,fraction)
  t=sum(len(p.vertices)-2 for p in leaves.data.polygons);leaftris.append(t)
  total=t+len(terrain.data.polygons)*2
  assert total<=40000 if fraction>.9 else total<=4000 if fraction<.2 else total>0
  print('LEAF_LITTER_GEOMETRY_OK',fraction,t,total,flush=True)
 assert leaftris[0]>leaftris[1]>leaftris[2]>0
 bpy.ops.wm.read_factory_settings(use_empty=True)
 mat=photo(folder,'SyntheticLavaOnly')
 assert lava_emission(mat,folder)=='emission_derived_from_verified_source_color'
 assert mat.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].is_linked
 print('DERIVED_EMISSION_SHADER_OK',flush=True)
print('SYNTHETIC_GEOMETRY_TEST_PASS')
