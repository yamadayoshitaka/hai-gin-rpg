"""DEV2 source-backed seven-lane proof. Blender >=4.0. Unapproved output, never edits registry.
Original materials/geometry are read-only. All renders are from independently reopened GLBs."""
import argparse, hashlib, json, math, random, struct, sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.noise import noise_vector
P=argparse.ArgumentParser();P.add_argument('--artifacts',type=Path,required=True);P.add_argument('--materials',type=Path,required=True);P.add_argument('--out',type=Path,required=True)
P.add_argument('--candidate',choices=('LEAF_LITTER','BOULDER','FERN','RIVERBANK','PATH_FOOT','FOREST_GRASS','SCATTERED_PEBBLES','RIVERBANK_CHANNEL_V2','PATH_FOOT_CARVED_V2','FOREST_GRASS_CLUMPS_V2'),required=True);P.add_argument('--revision',type=int,choices=range(1,6),required=True)
a=P.parse_args(sys.argv[sys.argv.index('--')+1:]);
NEW={'RIVERBANK_CHANNEL_V2':'RIVERBANK','PATH_FOOT_CARVED_V2':'PATH_FOOT','FOREST_GRASS_CLUMPS_V2':'FOREST_GRASS'}
IS_NEW=a.candidate in NEW
a.artifacts=a.artifacts.resolve();a.materials=a.materials.resolve();a.out=a.out.resolve()
out=a.out/('P1_'+a.candidate+'_V3_SOURCE_REDESIGN')/f'revision-{a.revision}'
out.mkdir(parents=True,exist_ok=False)
proof=json.loads((a.materials/'source-proof.json').read_text())
IDs={'rock':17896046426,'boulder':17892448131,'fern':17897414744,'grass':17898651847,'mountain':17898955229}
LIMIT={'near':12000,'mid':4000,'far':1500}
SZ={'near':1024,'mid':512,'far':256}
source_used=set()
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
def use(k):
 assert k in proof
 source_used.add(k)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def mesh(name,v,f,mat,uvs=None):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);m.materials.append(mat)
 if uvs:
  uv=m.uv_layers.new(name='UVMap')
  for p in m.polygons:
   for li in p.loop_indices:uv.data[li].uv=uvs[m.loops[li].vertex_index]
 for p in m.polygons:p.use_smooth=True
 return o
def mat_photo(k,lod):
 use(k)
 name=k+'_'+lod
 if name in bpy.data.materials:return bpy.data.materials[name]
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;link=m.node_tree.links;bs=n.get('Principled BSDF');bs.inputs['Metallic'].default_value=0
 for role,socket in [('color','Base Color'),('roughness','Roughness'),('normal','Normal')]:
  img=bpy.data.images.load(str(a.materials/k/lod/(role+'.jpg')),check_existing=True);img.colorspace_settings.name='sRGB' if role=='color' else 'Non-Color';img.pack()
  tx=n.new('ShaderNodeTexImage');tx.image=img
  if role=='normal':
   nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.75;link.new(tx.outputs['Color'],nm.inputs['Color']);link.new(nm.outputs['Normal'],bs.inputs['Normal'])
  else:link.new(tx.outputs['Color'],bs.inputs[socket])
 return m
def tris(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
def decimate(o,target):
 if tris(o)<=target:return
 bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('LOD preservation','DECIMATE');mod.ratio=target/tris(o)
 bpy.ops.object.modifier_apply(modifier=mod.name)
def normalize(o,extent=None):
 # Convert entire imported world transform to mesh; anchor actual base and footprint.
 o.data=o.data.copy();o.data.transform(o.matrix_world);o.parent=None;o.matrix_world.identity()
 lo=Vector(tuple(min(v.co[i] for v in o.data.vertices) for i in range(3)));hi=Vector(tuple(max(v.co[i] for v in o.data.vertices) for i in range(3)))
 center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
 fac=extent/max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z) if extent else 1.
 for v in o.data.vertices:v.co=(v.co-center)*fac
 o.data.update()
def source(k,choice=None,extent=None,target=None):
 use(k)
 root=a.artifacts/f'github-actions-artifact-{IDs[k]}'/'scan-source'
 ev=proof[k]['sourceEvidence']
 for f in ev['files']:assert sha(root/f['path'])==f['sha256']
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(next(root.glob('*.gltf'))))
 new=[o for o in bpy.data.objects if o not in before]
 meshes=[o for o in new if o.type=='MESH']
 if choice:
  matches=[o for o in meshes if o.name.split('.')[0].endswith(choice)]
  if len(matches)!=1:raise ValueError((choice,[o.name for o in meshes]))
  o=matches[0]
 else:
  if len(meshes)!=1:raise ValueError([o.name for o in meshes])
  o=meshes[0]
 normalize(o,extent)
 for q in new:
  if q!=o:bpy.data.objects.remove(q,do_unlink=True)
 if target:
  if k in ('rock','boulder','mountain'):
   import bmesh
   bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-5);bm.to_mesh(o.data);bm.free();o.data.update()
  decimate(o,target)
 return o
def duplicate(o,loc,scale=1,rot=0):
 p=o.copy();p.data=o.data;bpy.context.collection.objects.link(p);p.location=loc;p.scale=(scale,)*3;p.rotation_euler.z=rot;return p
def height(x,y):
 # Same continuous low-frequency height at every LOD; edge heights exactly zero.
 edge=max(0,1-(abs(x)/2)**4)*max(0,1-(abs(y)/2)**4)
 return edge*(.045*math.sin(x*2.1+y*.9)+.027*math.sin(y*4.8-x*1.7)+.018*math.sin(x*7+y*5))
def ground(lod,kind,fn=height,scale=4):
 n={'near':49,'mid':25,'far':13}[lod];v=[];uv=[];f=[]
 for j in range(n):
  y=-2+4*j/(n-1)
  for i in range(n):
   x=-2+4*i/(n-1);v.append((x,y,fn(x,y)));uv.append((i/(n-1)*scale/4,j/(n-1)*scale/4))
 for j in range(n-1):
  for i in range(n-1):
   z=j*n+i;f.append((z,z+1,z+n+1,z+n))
 return mesh(kind+' terrain',v,f,mat_photo(kind,lod),uv)
def blended_ground(lod,mode):
 # Revision 4: repair the actual ground substrate, not only grass count.
 # Preserve verified photographic PBR inputs while suppressing the white
 # atlas/substrate contamination through a separate soil/forest material.
 use('forest');use('road' if mode=='PATH_FOOT' else 'sparse')
 if a.revision<4 and not IS_NEW:return ground(lod,mode)
 o=ground(lod,'forest' if mode=='FOREST_GRASS' else 'road')
 m=o.data.materials[0]
 bs=m.node_tree.nodes.get('Principled BSDF')
 tex=next((n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and
           any(l.from_node==n and l.to_socket==bs.inputs['Base Color'] for l in m.node_tree.links)),None)
 if tex:
  # Convert overly bright pixels to darker organic soil, retaining
  # the photographic spatial variation instead of a flat replacement.
  ramp=m.node_tree.nodes.new('ShaderNodeValToRGB')
  ramp.color_ramp.elements[0].position=.08
  ramp.color_ramp.elements[0].color=(.055,.063,.036,1)
  ramp.color_ramp.elements[1].position=.90
  ramp.color_ramp.elements[1].color=(.24,.27,.13,1)
  rgb=m.node_tree.nodes.new('ShaderNodeRGBToBW')
  m.node_tree.links.new(tex.outputs['Color'],rgb.inputs['Color'])
  m.node_tree.links.new(rgb.outputs['Val'],ramp.inputs['Fac'])
  m.node_tree.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
 return o
def footpath_corridor(lod):
 # Distinct meandering compacted footpath with photographic gravel PBR.
 # Slightly raised above the soil to prevent z-fighting and ensure readable edge.
 n={'near':25,'mid':13,'far':7}[lod];v=[];f=[];uv=[]
 for j in range(n):
  y=-2+4*j/(n-1);center=.30*math.sin(y*1.45)
  for i in range(n):
   t=i/(n-1);x=center+(t*2-1)*.47
   shoulder=abs(2*t-1)
   z=height(x,y)+(.055 if IS_NEW else .013)*(1-shoulder*shoulder)+.006
   v.append((x,y,z));uv.append((t*1.8,j/(n-1)*3.0))
 for j in range(n-1):
  for i in range(n-1):
   k=j*n+i;f.append((k,k+1,k+n+1,k+n))
 return mesh('Distinct compacted gravel footpath',v,f,mat_photo('road',lod),uv)

def grass_scatter_r1(lod,mode):
 rng=random.Random(2178)
 # Use entire photographed/textured model elements. Never random card removal.
 base=source('grass',choice='medium_c',extent=.23,target=45)
 count={'near':100,'mid':26,'far':4}[lod]
 for i in range(count):
  for retry in range(80):
   x=rng.uniform(-1.92,1.92);y=rng.uniform(-1.92,1.92)
   if mode=='PATH_FOOT' and abs(x-.3*math.sin(y*1.45))>.72:break
   if mode=='FOREST_GRASS' and x+.27*math.sin(y*1.8)>.05:break
  else:continue
  duplicate(base,(x,y,height(x,y)-.014),rng.uniform(.75,1.4),rng.random()*math.tau)
 bpy.data.objects.remove(base,do_unlink=True)
def grass_scatter(lod,mode):
 # Revision 2: reconstruct curved, ridged individual blades, using a narrow
 # sample of an actual grass atlas (not a black-backed clump/billboard).
 if a.revision==1 and not IS_NEW:return grass_scatter_r1(lod,mode)
 use('grass')
 root=a.artifacts/f'github-actions-artifact-{IDs["grass"]}'/'scan-source'
 for f in proof['grass']['sourceEvidence']['files']:assert sha(root/f['path'])==f['sha256']
 m=bpy.data.materials.new('Grass blade atlas PBR');m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.72
 for suffix,role in [('diff','Base Color'),('nor_gl','Normal')]:
  f=next((root/'textures').glob('*_'+suffix+'_1k.jpg'));img=bpy.data.images.load(str(f),check_existing=True);img.colorspace_settings.name='sRGB' if suffix=='diff' else 'Non-Color';img.pack()
  tx=m.node_tree.nodes.new('ShaderNodeTexImage');tx.image=img
  if role=='Normal':
   nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.42;m.node_tree.links.new(tx.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs[role])
  else:m.node_tree.links.new(tx.outputs['Color'],bs.inputs[role])
 rng=random.Random(2178);v=[];faces=[];uv=[]
 # Nested clump and blade prefixes preserve positions at LOD changes.
 # Each blade has three cross-sections and a tip, ridged across its width.
 count=({'near':640,'mid':215,'far':92} if IS_NEW else {'near':600,'mid':205,'far':88} if a.revision>=5 else {'near':560,'mid':195,'far':85} if a.revision>=4 else {'near':540,'mid':190,'far':82} if a.revision>=3 else {'near':390,'mid':145,'far':67})[lod]
 for i in range(count):
  if i%6==0:
   for retry in range(80):
    cx=rng.uniform(-1.88,1.88);cy=rng.uniform(-1.88,1.88)
    if mode=='PATH_FOOT' and abs(cx-.3*math.sin(cy*1.45))>(.43 if a.revision>=3 else .55):break
    if mode=='FOREST_GRASS' and cx+.27*math.sin(cy*1.8)>(-.12 if a.revision>=3 else .08):break
   else:continue
  x=cx+rng.uniform(-.12,.12);y=cy+rng.uniform(-.12,.12);angle=rng.random()*math.tau
  h=rng.uniform(.07,.23);width=rng.uniform(.009,.021);bend=rng.uniform(.025,.16);z=height(x,y)-.005
  d=Vector((math.cos(angle),math.sin(angle),0));w=Vector((-d.y,d.x,0))
  q=len(v)
  # Sample interior of the long green blade on the actual source atlas;
  # UVs avoid the black backing. Mesh geometry, not alpha, defines silhouette.
  for j,t in enumerate((0,.42,.79)):
   center=Vector((x,y,z))+d*(bend*t*t)+Vector((0,0,h*t))
   for side in (-1,0,1):
    coord=center+w*(side*width*(1-t*.85)*.5)+d*(.003*(1-abs(side)))
    v.append(tuple(coord));uv.append((.929+side*.0015,.055+t*.27))
  tip=Vector((x,y,z))+d*bend+Vector((0,0,h));v.append(tuple(tip));uv.append((.929,.34))
  for j in range(2):
   for k in range(2):
    z0=q+j*3+k;faces.append((z0,z0+1,z0+4,z0+3))
  faces.extend([(q+6,q+7,q+9),(q+7,q+8,q+9)])
 if faces:mesh('Curved photographic-textured grass blades',v,faces,m,uv)
def pebbles(lod,bounds=2,number=None,river=False):
 rng=random.Random(413)
 count=number or {'near':22,'mid':12,'far':7}[lod]
 # Keep exact ground positions for LOD prefix and preserve real scan silhouette.
 base=source('rock',extent=.25,target=max(40,min(280,(LIMIT[lod]-({'near':4608,'mid':1152,'far':288}[lod])-( {'near':2048,'mid':512,'far':128}[lod] if river else 0))//count-10)))
 for i in range(count):
  y=rng.uniform(-bounds,bounds)
  x=rng.uniform(-bounds,bounds) if not river else .28*math.sin(y*1.2)+rng.choice([-.95,.95])+rng.uniform(-.27,.27)
  z=height(x,y) if not river else river_h(x,y)
  scale=rng.uniform(.45,1.7)
  duplicate(base,(x,y,z-.018),scale,rng.random()*math.tau)
 bpy.data.objects.remove(base,do_unlink=True)
def river_h(x,y):
 # Carved river channel with shallow banks along natural meander.
 q=abs(x-.28*math.sin(y*1.2))
 return -.20+.33*min(1,max(0,(q-.55)/.58))+.025*math.sin(y*4+x*3)*min(1,q)
def water(lod):
 m=bpy.data.materials.new('River water dielectric');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(.075,.155,.105,1)
 bs.inputs['Roughness'].default_value=.16
 bs.inputs['IOR'].default_value=1.333
 bs.inputs['Transmission Weight'].default_value=.90
 if IS_NEW:
  bs.inputs['Base Color'].default_value=(.82,.91,.85,1)
  bs.inputs['Roughness'].default_value=.045
  bs.inputs['Transmission Weight'].default_value=1.0
 elif a.revision>=5:
  # More physically neutral transmission: dark riverbed should be visible
  # through clear water rather than tinted uniformly dark.
  bs.inputs['Base Color'].default_value=(.65,.82,.74,1)
  bs.inputs['Roughness'].default_value=.065
  bs.inputs['Transmission Weight'].default_value=.98
 elif a.revision>=4:
  bs.inputs['Base Color'].default_value=(.045,.095,.075,1)
  bs.inputs['Roughness'].default_value=.11
  bs.inputs['Transmission Weight'].default_value=.97
 elif a.revision>=3:
  # Water remains dielectric, not an opaque painted blue/grey surface.
  bs.inputs['Base Color'].default_value=(.12,.23,.18,1)
  bs.inputs['Roughness'].default_value=.19
 elif a.revision>=2:
  bs.inputs['Base Color'].default_value=(.62,.78,.71,1)
  bs.inputs['Roughness'].default_value=.09
 n={'near':32,'mid':16,'far':8}[lod];verts=[];faces=[];uv=[]
 for j in range(n+1):
  y=-2+4*j/n
  for i in range(n+1):
   t=i/n;x=.28*math.sin(y*1.2)+(t*2-1)*.83
   z=-.035+.006*math.sin(y*24+x*9)+.004*math.cos(x*34-y*11)
   if a.revision>=2:
    # Interference of nonparallel ripples, with deterministic spatial envelope.
    z=-.035+(.004*math.sin(y*17+x*7.2+1.8*math.sin(x*3.9+y*2.3))+
      .003*math.sin(x*23.1-y*13.9+math.sin(y*6.2))+.0015*math.cos(x*38.5+y*29.2))*(.6+.4*math.sin(x*2.1+y*.9)**2)
   verts.append((x,y,z));uv.append((t,j/n))
 for j in range(n):
  for i in range(n):
   q=j*(n+1)+i;faces.append((q,q+1,q+n+2,q+n+1))
 return mesh('actual curved water channel',verts,faces,m,uv)
def build(lod):
 c=NEW.get(a.candidate,a.candidate)
 if c=='BOULDER':
  source('boulder',extent=2.6,target=LIMIT[lod]-10)
 elif c=='FERN':
  # use one single original plant, not whole vendor array; retain near/mid silhouette.
  source('fern',choice='_a',extent=.65,target={'near':780,'mid':420,'far':180}[lod] if a.revision>=2 else LIMIT[lod])
 elif c=='LEAF_LITTER':
  ground(lod,'forest',scale=4)
 elif c=='SCATTERED_PEBBLES':
  ground(lod,'road');pebbles(lod)
 elif c in ('PATH_FOOT','FOREST_GRASS'):
  blended_ground(lod,c)
  if c=='PATH_FOOT' and (a.revision>=5 or IS_NEW):footpath_corridor(lod)
  grass_scatter(lod,c)
 elif c=='RIVERBANK':
  ground(lod,'road',river_h);water(lod)
  # bank dressing, not floating stones
  pebbles(lod,1.82, {'near':10,'mid':7,'far':4}[lod],True)
 else:raise ValueError(c)
def packed_images_resize(lod):
 # Preserve original material topology. Imported glTF texture maps are already
 # authored in the right color space; build LOD derivatives, not fake textures.
 # Skip procedural Blender images (photo-blended output already sized).
 n=SZ[lod]
 for im in bpy.data.images:
  if im.users and im.size[0]>0 and im.size[1]>0 and im.source=='FILE':
   if max(im.size)>n:
    factor=n/max(im.size);im.scale(max(1,round(im.size[0]*factor)),max(1,round(im.size[1]*factor)))
   im.pack()
def glb_summary(path):
 raw=path.read_bytes();magic,ver,length=struct.unpack_from('<4sII',raw)
 assert magic==b'glTF' and ver==2 and length==len(raw)
 n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n])
 counts=[sum(j['accessors'][p['indices']]['count']//3 for p in m['primitives']) for m in j['meshes']]
 # Count instances as actual visible triangles, not merely unique meshes.
 total=sum(counts[node['mesh']] for node in j['nodes'] if 'mesh' in node)
 assert total<=LIMIT[path.stem],(path.stem,total,LIMIT[path.stem])
 assert j.get('images') and all('bufferView' in i for i in j['images'])
 return {'triangles':total,'meshes':len(j['meshes']),'images':len(j['images']),'bytes':len(raw),'sha256':sha(path),'extensions':j.get('extensionsUsed',[])}
def render(path,lod):
 reset();bpy.ops.import_scene.gltf(filepath=str(path));scene=bpy.context.scene
 models=[o for o in scene.objects if o.type=='MESH'];assert models
 coords=[o.matrix_world@Vector(v) for o in models for v in o.bound_box]
 lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)));hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)));center=(lo+hi)/2;span=max(hi-lo)
 scene.render.engine='CYCLES';scene.cycles.samples=24 if lod=='near' else 16;scene.cycles.use_denoising=False
 scene.render.resolution_x=700 if lod=='near' else 520;scene.render.resolution_y=560 if lod=='near' else 416;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG'
 scene.world=bpy.data.worlds.new('Neutral daylight');scene.world.use_nodes=True;w=scene.world.node_tree;bg=w.nodes.get('Background');sky=w.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(46);sky.sun_rotation=math.radians(135);sky.sun_disc=False;w.links.new(sky.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=.28
 sun=bpy.data.lights.new('Sun',type='SUN');sun.energy=2.0;sun.angle=math.radians(7);ob=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(ob);ob.rotation_euler=(math.radians(32),math.radians(-38),math.radians(28))
 # Only the diagnostic stage receives a neutral receiving plane. It is not exported.
 floor=bpy.data.materials.new('Neutral studio');floor.diffuse_color=(.12,.12,.12,1)
 bpy.ops.mesh.primitive_plane_add(size=span*200,location=(center.x,center.y,lo.z-.025*span));bpy.context.object.data.materials.append(floor)
 cam=bpy.data.cameras.new('Camera');cam.type='ORTHO';cam.ortho_scale=span*1.55;obj=bpy.data.objects.new('Camera',cam);scene.collection.objects.link(obj);scene.camera=obj
 scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.30
 imgs=[]
 for label,vec in [('front',Vector((1,-1,.85))),('rear',Vector((-1,1,.75)))]:
  if lod!='near' and label=='rear':continue
  obj.location=center+vec.normalized()*span*3;obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
  file=out/f'{lod}-{label}.png';scene.render.filepath=str(file);bpy.ops.render.render(write_still=True);imgs.append({'file':file.name,'sha256':sha(file)})
 return imgs
records=[]
for lod in ('near','mid','far'):
 reset();build(lod);packed_images_resize(lod);path=out/f'{lod}.glb'
 count=sum(tris(o) for o in bpy.context.scene.objects if o.type=='MESH')
 if count>LIMIT[lod]:raise RuntimeError(f'TRIANGLE_LIMIT {a.candidate} {lod} {count}>{LIMIT[lod]}')
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_apply=True,export_image_format='AUTO',export_tangents=True,export_extras=False)
 rec=glb_summary(path);rec['lod']=lod;rec['renders']=render(path,lod);records.append(rec)
assert records[0]['triangles']>=records[1]['triangles']>=records[2]['triangles']
manifest={'candidateId':'P1_'+a.candidate+'_V3_SOURCE_REDESIGN','revision':a.revision,'revisionLimit':5,'approved':False,'placementAllowed':False,'publicationAllowed':False,'sources':{k:proof[k] for k in sorted(source_used)},'lods':records,'manualVisualReviewRequired':True}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('PILOT_DONE',a.candidate,[(r['lod'],r['triangles'],r['bytes']) for r in records],flush=True)
