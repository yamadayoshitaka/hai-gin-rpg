#!/usr/bin/env python3
"""Isolated V2 geometry prototypes. No registry, 2D, or approval writes."""
import argparse,json,math,random,sys
from pathlib import Path
import bpy
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--backlog',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
ap.add_argument('--revision',type=int,default=0,choices=range(0,6))
ap.add_argument('--diagnostics',type=Path,default=None)
ap.add_argument('--shape-feedback',type=Path,default=None)
ap.add_argument('--lane',required=True,choices=['terrain','relief','vegetation','water','road','transition','detail'])
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
data=json.loads(args.backlog.read_text())
items=[x for x in data['candidates'] if x['lane']==args.lane]
assert items and not data['approved'] and not data['placementAllowed']
args.output.mkdir(parents=True,exist_ok=True)
diagnostics={}
shape_feedback={}
if args.shape_feedback:
 shape_report=json.loads(args.shape_feedback.read_text())
 assert shape_report['lane']==args.lane
 shape_feedback={x['candidateId']:x for x in shape_report['candidates']}
if args.diagnostics:
 report=json.loads(args.diagnostics.read_text())
 assert report['lane']==args.lane
 diagnostics={x['candidateId']:x for x in report['candidates']}
def mat(name,rgb,rough=.75,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 return m
def geological_pbr(m, kind):
 """Object-space multiscale color and micro-normal detail; exportable glTF nodes."""
 nodes=m.node_tree.nodes; links=m.node_tree.links
 bsdf=nodes.get('Principled BSDF')
 tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value={'rock':7.5,'earth':13.0,'sand':19.0,'snow':11.0}.get(kind,10)
 tex.inputs['Detail'].default_value=5.0
 ramp=nodes.new('ShaderNodeValToRGB')
 colors={'rock':((.075,.068,.060,1),(.43,.39,.33,1)),
         'earth':((.065,.043,.026,1),(.37,.26,.15,1)),
         'sand':((.28,.19,.095,1),(.75,.62,.39,1)),
         'snow':((.46,.50,.53,1),(.91,.93,.94,1))}
 lo,hi=colors.get(kind,colors['earth'])
 ramp.color_ramp.elements[0].color=lo;ramp.color_ramp.elements[1].color=hi
 links.new(tex.outputs['Fac'],ramp.inputs['Fac']);links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
 bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24
 bump.inputs['Distance'].default_value=.035 if kind=='rock' else .012
 links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
 rough=nodes.new('ShaderNodeMapRange');rough.inputs['From Min'].default_value=0;rough.inputs['From Max'].default_value=1
 rough.inputs['To Min'].default_value=.61;rough.inputs['To Max'].default_value=.93
 links.new(tex.outputs['Fac'],rough.inputs['Value']);links.new(rough.outputs['Result'],bsdf.inputs['Roughness'])
def layered_water(m):
 nodes=m.node_tree.nodes; links=m.node_tree.links; p=nodes.get('Principled BSDF')
 p.inputs['Roughness'].default_value=.13
 p.inputs['Metallic'].default_value=0
 p.inputs['Alpha'].default_value=.84
 m.diffuse_color=(.055,.19,.24,.84)
 noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=27
 noise.inputs['Detail'].default_value=4
 bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.018
 links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
def bark_detail(m):
 nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF')
 tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=32;tex.inputs['Detail'].default_value=4
 bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.35;bump.inputs['Distance'].default_value=.012
 links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
def fractal(x,y,seed=0):
 return (.53*math.sin(2.7*x+1.8*y+seed)*math.cos(3.3*y-.8*x)
        +.23*math.sin(7.3*x-4.1*y+seed*.3)*math.cos(5.1*y+3.2*x)
        +.10*math.sin(16.4*x+11.3*y)*math.cos(13.2*y-8.7*x))
def export_safe_material(m):
 """Create UV-mapped packed raster PBR textures rather than flattening procedural nodes.
 The generated textures are deterministic, glTF-compatible, and shared by meshes
 using each material. No photoreal approval is implied by texture presence.
 """
 p=m.node_tree.nodes.get('Principled BSDF')
 if p is None:return
 import math
 name=m.name.lower()
 palette={
  'earth':((.075,.052,.030),(.34,.23,.12)),
  'weathered_stone':((.095,.085,.077),(.48,.44,.39)),
  'sand':((.34,.24,.12),(.78,.65,.42)),
  'wood':((.095,.045,.022),(.43,.24,.105)),
  'snow':((.53,.57,.61),(.96,.97,.98)),
  'foliage':((.045,.13,.025),(.28,.43,.11)),
  'water':((.025,.12,.16),(.12,.35,.40)),
  'steel':((.23,.25,.27),(.52,.55,.58)),
 }
 lo,hi=next(((v[0],v[1]) for k,v in palette.items() if k in name),
            ((.12,.09,.06),(.42,.32,.19)))
 size=128
 color=bpy.data.images.new(m.name+'_basecolor',width=size,height=size,alpha=True)
 normal=bpy.data.images.new(m.name+'_normal',width=size,height=size,alpha=True)
 def height(u,v):
  return (.50+.23*math.sin(u*19.1+v*8.3)*math.cos(v*23.7-u*5.1)
          +.13*math.sin(u*51.3-v*27.1)*math.cos(v*46.7+u*15.9)
          +.07*math.sin(u*103.1+v*88.3))
 rgba=[];nrgba=[]
 for y in range(size):
  v=y/size
  for x in range(size):
   u=x/size
   h=max(0,min(1,height(u,v)))
   rgba.extend([lo[i]*(1-h)+hi[i]*h for i in range(3)]+[1])
   dx=(height((x+1)/size,v)-height((x-1)/size,v))*2
   dy=(height(u,(y+1)/size)-height(u,(y-1)/size))*2
   nx,ny,nz=-dx,-dy,1.0
   length=math.sqrt(nx*nx+ny*ny+nz*nz)
   nrgba.extend([.5+.5*nx/length,.5+.5*ny/length,.5+.5*nz/length,1])
 color.pixels[:]=rgba;normal.pixels[:]=nrgba
 for im in (color,normal):
  im.file_format='PNG';im.pack()
 normal.colorspace_settings.name='Non-Color'
 for link in list(m.node_tree.links):
  if link.to_node==p and link.to_socket.name in ('Base Color','Roughness','Normal'):
   m.node_tree.links.remove(link)
 base_node=m.node_tree.nodes.new('ShaderNodeTexImage');base_node.image=color
 norm_node=m.node_tree.nodes.new('ShaderNodeTexImage');norm_node.image=normal
 normal_map=m.node_tree.nodes.new('ShaderNodeNormalMap');normal_map.inputs['Strength'].default_value=.7
 m.node_tree.links.new(base_node.outputs['Color'],p.inputs['Base Color'])
 m.node_tree.links.new(norm_node.outputs['Color'],normal_map.inputs['Color'])
 m.node_tree.links.new(normal_map.outputs['Normal'],p.inputs['Normal'])
 p.inputs['Roughness'].default_value=.15 if 'water' in name else .80
 # Project each polygon on its dominant axis so vertical rocks and trunks
 # receive a texture as well as horizontal ground.
 for obj in bpy.context.scene.objects:
  if obj.type!='MESH' or not any(slot==m for slot in obj.data.materials):continue
  mesh=obj.data
  uv=mesh.uv_layers.active or mesh.uv_layers.new(name='PBR_UV')
  slot=next((i for i,mat in enumerate(mesh.materials) if mat==m),None)
  if slot is None:continue
  for poly in mesh.polygons:
   if poly.material_index!=slot:continue
   normal_axis=max(range(3),key=lambda i:abs(poly.normal[i]))
   axes=((1,2),(0,2),(0,1))[normal_axis]
   for li in poly.loop_indices:
    co=mesh.vertices[mesh.loops[li].vertex_index].co
    uv.data[li].uv=(co[axes[0]]*.38+.5,co[axes[1]]*.38+.5)
def assert_lod_budget(lod):
 # Guard against silently exporting extremely dense meshes.
 triangles=sum(len(poly.vertices)-2 for obj in bpy.context.scene.objects if obj.type=='MESH' for poly in obj.data.polygons)
 limit={'near':140000,'mid':65000,'far':25000}[lod]
 if triangles>limit:raise RuntimeError(f'LOD_TRIANGLE_BUDGET_EXCEEDED {lod} {triangles}>{limit}')
 return triangles
def cube(loc,scale,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.scale=scale;o.data.materials.append(m);return o
def ico(loc,scale,m,sub=2):
 """Faceted weathered rock, not a mathematically smooth ellipsoid.
 Deterministic anisotropic erosion changes the actual exported mesh vertices.
 """
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
 o=bpy.context.object;o.scale=scale;o.data.materials.append(m)
 if 'stone' in m.name or 'ground_variation' in m.name:
  seed=sum(ord(c) for c in m.name)
  for v in o.data.vertices:
   x,y,z=v.co
   warp=(.14*math.sin(x*7.7+y*3.3+seed)*math.cos(z*6.1-y*4.7)
        +.075*math.sin(y*15.1+z*9.7+seed*.2))
   v.co*=1+warp
  o.data.update()
 return o
def beam(a,b,r,m):
 v=Vector(b)-Vector(a);o=cube((Vector(a)+Vector(b))*.5,(r,r,v.length),m);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def surface(fn,m,res=25):
 verts=[];faces=[]
 for j in range(res):
  y=-2+4*j/(res-1)
  for i in range(res):
   x=-2+4*i/(res-1);verts.append((x,y,fn(x,y)))
 for j in range(res-1):
  for i in range(res-1):
   k=j*res+i;faces.append((k,k+1,k+res+1,k+res))
 mesh=bpy.data.meshes.new('continuous_topography');mesh.from_pydata(verts,[],faces);mesh.update()
 o=bpy.data.objects.new('terrain_mesh',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
out=[]
for item in items:
 for lod in ('near','mid','far'):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  cid=item['proposedCandidateId'];key=cid.replace('P1_','').replace('_V2_REDESIGN','')
  feedback=diagnostics.get(cid,{})
  shape=shape_feedback.get(cid,{})
  shape_actions=set(shape.get('shapeActions',[]))
  if shape_actions and not args.revision:raise RuntimeError('Shape remediation requires revision > 0')
  actions=set(feedback.get('regressionActions',[]))
  detail_fix='increase_visible_geometry_structure_and_silhouette' in actions
  tone_fix='increase_material_color_variation_and_surface_detail' in actions
  relief_fix='improve_surface_relief_and_light_response' in actions
  rng=random.Random(cid+lod+':redesign:'+str(args.revision));level={'near':1,'mid':.5,'far':.22}[lod]
  earth=mat('earth',(.30,.24,.16));rock=mat('weathered_stone',(.36,.34,.32))
  if tone_fix and args.revision:
   earth.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.30+.025*args.revision,.24,.16,1)
   rock.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.36,.34+.015*args.revision,.32,1)
  grass=mat('foliage',(.16,.31,.12),.68 if args.revision and actions else .75);water=mat('water',(.05,.23,.35),.16)
  if args.revision and actions:
   for material in (earth,rock,grass):
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=max(.35,min(.95,.65+.045*args.revision))
   # Geometry remediation: candidate-specific surface relief and real mesh scatter.

  sand=mat('sand',(.62,.48,.27));wood=mat('wood',(.28,.17,.09))
  snow=mat('snow',(.79,.81,.83));metal=mat('steel',(.35,.37,.39),.3,.55)
  for material,kind in ((earth,'earth'),(rock,'rock'),(sand,'sand'),(snow,'snow')):geological_pbr(material,kind)
  layered_water(water);bark_detail(wood)
  if shape_actions.intersection({'increase_relief_and_erosion','improve_silhouette','add_geological_strata','add_road_ruts_and_banks','reshape_water_shoreline'}):relief_fix=True
  if shape_actions.intersection({'replace_symbolic_primitives','add_branch_leaf_structure','reshape_cave_entrance'}):detail_fix=True
  count=0
  if args.lane in ('terrain','relief','transition','water','road'):
   if args.lane=='terrain':
    amplitude=(.32 if key in ('DUNE','WETLAND') else .08)*(1+.08*args.revision)*(1.35 if relief_fix else 1.15 if actions else 1)
    base=sand if key=='DUNE' else grass if 'MOSS' in key else rock if 'ASH' in key or 'GRAVEL' in key else earth
    ground=surface(lambda x,y:amplitude*math.sin(x*1.4+y*.35)*math.cos(y*.9)+.11*fractal(x,y,len(key)*.15),base,65 if lod=='near' else 33 if lod=='mid' else 17);count+=1
    # Geometry + material diversity is candidate-specific, not exposure-only.
    palette={
     'GRAVEL':[(.24,.23,.21),(.43,.41,.37),(.32,.31,.29)],
     'FARMLAND':[(.18,.105,.055),(.29,.18,.085),(.13,.09,.055)],
     'WETLAND':[(.12,.16,.09),(.22,.20,.12),(.09,.12,.10)],
     'MOSS_GROUND':[(.07,.17,.055),(.16,.28,.085),(.23,.22,.12)],
     'LEAF_LITTER':[(.31,.15,.055),(.48,.26,.07),(.20,.12,.055)],
     'VOLCANIC_ASH':[(.10,.10,.105),(.18,.18,.18),(.24,.22,.21)],
     'DUNE':[(.58,.43,.23),(.72,.59,.35),(.47,.33,.17)]}
    colors=palette.get(key,[(.22,.18,.12),(.30,.25,.17),(.18,.16,.12)])
    mats=[mat('ground_variation_'+str(i),c) for i,c in enumerate(colors)]
    for m in mats:ground.data.materials.append(m)
    for poly in ground.data.polygons:
     cx=ground.data.vertices[poly.vertices[0]].co.x
     cy=ground.data.vertices[poly.vertices[0]].co.y
     v=math.sin(cx*5.4+cy*2.1)+math.sin(cx*2.6-cy*6.3)
     poly.material_index=1+(0 if v<-.35 else 1 if v<.65 else 2)
    # Surface scatter uses actual meshes, LOD-scaled and seeded deterministically.
    scatter_n=int((90 if lod=='near' else 28 if lod=='mid' else 7)*(1+.10*args.revision)*(1.4 if detail_fix else 1.2 if actions else 1))
    if key in ('GRAVEL','VOLCANIC_ASH','LEAF_LITTER','MOSS_GROUND','WETLAND','FARMLAND'):
     for k in range(scatter_n):
      x=rng.uniform(-1.85,1.85);y=rng.uniform(-1.85,1.85)
      z=amplitude*math.sin(x*1.4+y*.35)*math.cos(y*.9)+.025*math.sin(7*x+3*y)
      if key in ('GRAVEL','VOLCANIC_ASH'):
       r=rng.uniform(.035,.095)
       ico((x,y,z+r*.3),(r,r*.7,r*.35),mats[k%3],1);count+=1
      elif key=='LEAF_LITTER':
       r=rng.uniform(.065,.15)
       o=cube((x,y,z+.02),(r,r*.5,.009),mats[k%3]);o.rotation_euler.z=rng.random()*6.28;count+=1
      elif key in ('WETLAND','MOSS_GROUND'):
       r=rng.uniform(.06,.16)
       ico((x,y,z+.035),(r,r,.065),mats[k%3],1);count+=1
      else:
       r=rng.uniform(.08,.17)
       o=cube((x,y,z+.02),(r,.035,.025),mats[k%3]);o.rotation_euler.z=rng.random()*6.28;count+=1
   elif args.lane=='relief':
    h=(1.5 if any(k in key for k in ('MOUNTAIN','RIDGE','RAVINE','VALLEY','PASS','CLIFF')) else .45)*(1.22 if relief_fix else 1)
    def relief_height(x,y):
     f=fractal(x,y,len(key)*.21)
     if key in ('VALLEY','RAVINE','MOUNTAIN_PASS'):
      corridor=.20*math.sin(y*.72)
      width=.50 if key=='VALLEY' else .24 if key=='RAVINE' else .43
      d=abs(x-corridor)
      return max(0,d-width)**(.9 if key=='RAVINE' else 1.45)*h + .15*f
     if key in ('BOULDER','GIANT_BOULDER','SMALL_STONE','ROCK_CLUSTER'):
      radius={'BOULDER':1.1,'GIANT_BOULDER':1.55,'SMALL_STONE':.65,'ROCK_CLUSTER':1.7}[key]
      d=math.sqrt((x*.91)**2+(y*1.12)**2)
      return h*max(0,1-d/radius)**.53 + .23*f*max(0,1-d/radius)
     if key=='PLATEAU':
      d=max(abs(x)*.75,abs(y)*.8)
      return h*(1/(1+math.exp(12*(d-1.2))))+.16*f
     if key=='SNOW_MOUNTAIN':
      return h*max(0,1-math.sqrt((x*.55)**2+(y*.7)**2)/1.65)**1.25 + .24*f
     return h*max(0,abs(math.sin(x*.85)*math.cos(y*.7)))+.28*f
    surface(relief_height,snow if 'SNOW' in key else rock,65 if lod=='near' else 33 if lod=='mid' else 17);count+=1
   elif args.lane=='water':
    surface(lambda x,y:.025*math.sin(x*3+y*1.5)+(.035 if relief_fix else .012)*fractal(x,y,3),water,65 if lod=='near' else 33 if lod=='mid' else 17);count+=1
    if key not in ('OCEAN','LAKE','POND'):
     for i in range(max(3,int(22*level))):
      y=-1.8+3.6*i/max(2,int(22*level)-1);x=.7*math.sin(y*.85)
      ico((x+1.3,y,.12),(.23,.23,.14),rock);count+=1
   elif args.lane=='road':
    surface(lambda x,y:.035*math.sin(x*3+y*2)+(.06 if relief_fix else .025)*fractal(x,y,len(key)),sand if 'GRAVEL' in key or 'FOOT' in key else earth,49 if lod=='near' else 25);count+=1
    if key in ('BRIDGE','ROAD_EMBANKMENT','ROAD_CUT'):
     for side in (-1,1):
      for j in range(5):
       y=-1.8+j*.9;beam((side*1.5,y,0),(side*1.5,y,.6),.06,metal);count+=1
      beam((side*1.5,-1.8,.55),(side*1.5,1.8,.55),.065,metal);count+=1
     if key=='BRIDGE':
      for y in (-1.4,1.4):
       for x in (-1.25,1.25):beam((x,y,-.9),(x,y,0),.22,rock);count+=1
    elif key=='STEPPING_STONES':
     for j in range(max(4,int(12*level))):
      y=-1.7+3.4*j/max(3,int(12*level)-1)
      ico(((-1)**j*.2,y,.13),(.42,.32,.17),rock);count+=1
    else:
     for j in range(max(6,int(25*level))):
      y=rng.uniform(-1.8,1.8);x=rng.uniform(-.6,.6)+(.55*math.sin(y) if key=='ROAD_CURVE' else 0)
      ico((x,y,.06),(.08,.09,.045),rock,1);count+=1
   else:
    iswater=any(k in key for k in ('RIVER','WATER','OCEAN','REEF'))
    surface(lambda x,y:.08*math.tanh(2*(y-.5*math.sin(x*1.3)))+.028*fractal(x,y,len(key)),water if iswater else grass,49 if lod=='near' else 25);count+=1
    for j in range(max(4,int(16*level))):
     x=rng.uniform(-1.8,1.8);y=.5*math.sin(x*1.3)+rng.uniform(-.15,.15)
     ico((x,y,.10),(.13,.12,.08),rock,1);count+=1
  elif args.lane=='vegetation':
   surface(lambda x,y:.012*math.sin(x*4+y*2)+.014*fractal(x,y,len(key)),earth,33 if lod=='near' else 17);count+=1
   n=max(2,int(13*level*(1+.10*args.revision)))
   for i in range(n):
    x=rng.uniform(-1.65,1.65);y=rng.uniform(-1.65,1.65)
    if key in ('DEAD_TREE','FALLEN_TREE','STUMP'):
     h=.28 if key=='STUMP' else 1.3
     a=(x,y,.03);b=(x+(.75 if key=='FALLEN_TREE' else 0),y,h if key!='FALLEN_TREE' else .12)
     beam(a,b,.13,wood);count+=1
     if key!='STUMP':
      for k in range(4):
       z=h*(.45+.1*k) if key!='FALLEN_TREE' else .12
       beam((x,y,z),(x+rng.uniform(-.55,.55),y+rng.uniform(-.5,.5),z+.22),.035,wood);count+=1
    else:
     h=.45 if key in ('FERN','REED') else .06
     beam((x,y,0),(x,y,h),.012,grass);count+=1
     for k in range(7 if lod=='near' else 4 if lod=='mid' else 2):
      theta=2*math.pi*k/(7 if lod=='near' else 4 if lod=='mid' else 2)
      length=.17+rng.uniform(0,.16)
      dx=math.cos(theta);dy=math.sin(theta)
      verts=[(x,y,h*.4),(x+dx*length*.5-dy*.045,y+dy*length*.5+dx*.045,h*.7),
       (x+dx*length,y+dy*length,h*.57),(x+dx*length*.5+dy*.045,y+dy*length*.5-dx*.045,h*.7)]
      mesh=bpy.data.meshes.new('leaf_blade');mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.update()
      leaf=bpy.data.objects.new('leaf_blade',mesh);bpy.context.collection.objects.link(leaf);leaf.data.materials.append(grass);count+=1
  else:
   surface(lambda x,y:.02*math.sin(x*3+y*2)+.02*fractal(x,y,len(key)),earth,33 if lod=='near' else 17);count+=1
   if key=='CAVE_ENTRANCE':
    # Continuous rock arch with an open entrance, replacing stacked spheres.
    segments=32 if lod=='near' else 20 if lod=='mid' else 12
    verts=[];faces=[]
    for j in range(segments+1):
     t=math.pi*j/segments
     x=1.35*math.cos(t);z=.12+1.55*math.sin(t)
     for depth,rad in ((-.38,.31),(.38,.31)):
      for side in (-1,1):
       verts.append((x+side*rad*math.cos(t),depth,z+side*rad*math.sin(t)))
    for j in range(segments):
     k=j*4
     for q in range(4):faces.append((k+q,k+(q+1)%4,k+4+(q+1)%4,k+4+q))
    archmesh=bpy.data.meshes.new('continuous_eroded_cave_arch')
    archmesh.from_pydata(verts,[],faces);archmesh.update()
    arch=bpy.data.objects.new('cave_rock_arch',archmesh)
    bpy.context.collection.objects.link(arch);arch.data.materials.append(rock);count+=1
    for i in range(9 if lod=='near' else 5):
     t=math.pi*i/(28 if lod=='near' else 12)
     ico((1.3*math.cos(t),rng.uniform(-.14,.14),.15+1.5*math.sin(t)),(.23+rng.random()*.14,.40,.23+rng.random()*.12),rock,1);count+=1
    shadow=mat('cave_interior',(.009,.009,.012),1)
    cube((0,.37,.68),(2.1,.035,1.22),shadow);count+=1
   elif key=='DRIFTWOOD':
    for i in range(max(3,int(7*level))):
     x=rng.uniform(-1.2,1.2);y=rng.uniform(-1.2,1.2)
     beam((x-.5,y,.1),(x+.5,y+.2,.13),.075,wood);count+=1
   else:
    for i in range(max(4,int(17*level))):
     x=rng.uniform(-1.6,1.6);y=rng.uniform(-1.6,1.6)
     ico((x,y,.12),(.17,.20,.16),rock);count+=1
  assert count>0
  # Fail closed on LOD geometry, and export explicit glTF-compatible values.
  triangles=assert_lod_budget(lod)
  for material in bpy.data.materials:export_safe_material(material)
  path=args.output/(cid+'_'+lod+'.glb')
  bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB')
  assert path.stat().st_size>1024
  out.append({'candidateId':cid,'sourceCandidateId':item['sourceCandidateId'],'lod':lod,'file':path.name,'addedGeometry':count,'triangles':triangles,'materialExportFallback':None,'pbrTextures':'packed_uv_basecolor_and_normal_png','approved':False,'photorealApproved':False,'placementAllowed':False,'trial':True,'redesignRevision':args.revision,'diagnosticActions':sorted(actions),'shapeActions':sorted(shape_actions)})
(args.output/'manifest.json').write_text(json.dumps({'lane':args.lane,'version':'V2_REDESIGN','redesignRevision':args.revision,'outputs':out,'approved':False,'placementAllowed':False,'photorealApproved':False},indent=2)+'\n')
print('V2_GLBS',args.lane,len(out))
