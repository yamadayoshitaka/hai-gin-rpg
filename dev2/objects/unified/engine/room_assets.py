"""Create independently registered room objects, then assemble house by immutable asset refs."""
import bpy, math, json, sys, hashlib, struct
from pathlib import Path
from mathutils import Vector, Matrix
from math import radians,pi
root=Path(__file__).resolve().parents[2]
engine=Path(__file__).resolve().parent
registry=json.loads((root/'registry.json').read_text())
reg={x['id']:x for x in registry['items']}
masters={x['id']:x for x in json.loads((root/'materials.json').read_text())['items']}
textures=json.loads((engine/'room-materials.json').read_text())
refs={x['id']:x for x in json.loads((engine/'room-reference-intake.json').read_text())}
output=Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else engine/'candidates'
output.mkdir(parents=True,exist_ok=True)
WOOD='WOOD_DARK_OAK';STONE='STONE_GREY_DRAFT';IRON='METAL_DARK_IRON';BRASS='METAL_BRASS'
def js(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gltf_data(p):
 b=p.read_bytes();assert b[:4]==b'glTF' and len(b)==struct.unpack('<I',b[8:12])[0];return json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]])
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
 global parts,materials;parts=[];materials={}
def mat(mid):
 if mid in materials:return materials[mid]
 m=bpy.data.materials.new(mid);m.use_nodes=True;s=m.node_tree.nodes.get('Principled BSDF')
 p=masters.get(mid,{}).get('pbr',{'baseColor':[.3,.3,.3,1],'metallic':0,'roughness':.8})
 s.inputs['Base Color'].default_value=p['baseColor'];s.inputs['Metallic'].default_value=p['metallic'];s.inputs['Roughness'].default_value=p['roughness']
 t=textures.get(mid)
 if t:
  nt=m.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/t['baseColor']),check_existing=True);nt.links.new(tex.outputs['Color'],s.inputs['Base Color']);s.inputs['Roughness'].default_value=t['roughness']
  n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(root/t['normal']),check_existing=True);n.image.colorspace_settings.name='Non-Color';nm=nt.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.6;nt.links.new(n.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],s.inputs['Normal'])
 materials[mid]=m;return m
def uv_meters(o,mid,whole=False):
 t=textures.get(mid)
 if not t:return
 mesh=o.data;uv=mesh.uv_layers.active or mesh.uv_layers.new(name='MetricUV');tile=t['tileSizeM'];size=o.dimensions
 for face in mesh.polygons:
  n=face.normal;axis=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=axis]
  if mid==WOOD and size[axes[1]]>size[axes[0]]:axes.reverse()
  for li in face.loop_indices:
   v=mesh.vertices[mesh.loops[li].vertex_index].co
   uv.data[li].uv=((v[axes[0]]/max(size[axes[0]],.001)+.5,v[axes[1]]/max(size[axes[1]],.001)+.5) if whole else (v[axes[0]]/tile[0], v[axes[1]]/tile[1]))
def box(id,c,s,mid,rot=(0,0,0),bevel=.012,whole=False,shape='box',record=True):
 if shape=='ellipsoid':bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.5,location=c)
 elif shape=='gable':
  mesh=bpy.data.meshes.new(id+'_mesh');mesh.from_pydata([(-.5,-.5,-.5),(.5,-.5,-.5),(0,-.5,.5),(-.5,.5,-.5),(.5,.5,-.5),(0,.5,.5)],[],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]);mesh.update();o=bpy.data.objects.new(id,mesh);bpy.context.collection.objects.link(o);o.location=c;bpy.context.view_layer.objects.active=o;o.select_set(True)
 else:bpy.ops.mesh.primitive_cube_add(size=1,location=c)
 o=bpy.context.object;o.name=id;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat(mid));uv_meters(o,mid,whole);o.rotation_euler=tuple(map(radians,rot))
 if bevel and shape=='box':
  m=o.modifiers.new('rounded_edges','BEVEL');m.width=min(bevel,min(s)*.2);m.segments=2;m.limit_method='ANGLE';w=o.modifiers.new('weighted_normals','WEIGHTED_NORMAL')
 if record:parts.append(dict(id=id,materialId=mid,centerM=list(c),sizeM=list(s),shape=shape,rotationDeg=list(rot)))
 return o
def B(id,c,s,mid=WOOD,**k):return box(id,c,s,mid,**k)
def knob(id,c):return B(id,c,(.045,.045,.045),IRON,shape='ellipsoid')
def frame(prefix,w,d,h,z=0):
 for x in [-1,1]:
  for y in [-1,1]:
   B(prefix+f'Leg{x}_{y}',(x*(w/2-.065),y*(d/2-.065),z+h/2),(.09,.09,h))
def paneldoor(prefix,c,w,h,m=WOOD):
 x,y,z=c;B(prefix+'Panel',(x,y,z),(w,.045,h),m)
 for s in [-1,1]:
  B(prefix+f'Stile{s}',(x+s*(w/2-.035),y-.024,z),(.055,.035,h))
  B(prefix+f'Rail{s}',(x,y-.024,z+s*(h/2-.035)),(w,.035,.055))
  B(prefix+f'Hinge{s}',(x-w/2+.06,y-.052,z+s*h*.29),(.14,.025,.034),IRON)
 knob(prefix+'Pull',(x+w*.31,y-.07,z))
def bench():
 B('Seat',(0,0,.465),(1.25,.42,.10));frame('Bench',1.15,.36,.415)
 B('Stretcher',(0,0,.19),(1.04,.08,.09))
 for y in [-.16,.16]:B('Apron'+str(y),(0,y,.37),(1.1,.05,.12))
def counter():
 frame('Cabinet',1.50,.62,.14);B('Body',(0,0,.51),(1.44,.57,.75));B('Worktop',(0,0,.94),(1.58,.67,.10))
 for x in [-.36,.36]:
  paneldoor('Door'+str(x),(x,-.31,.47),.66,.56)
  B('Drawer'+str(x),(x,-.31,.80),(.66,.055,.15));knob('DrawerPull'+str(x),(x,-.36,.80))
def hearth():
 B('HearthSlab',(0,0,.10),(1.55,.90,.20),STONE)
 B('Back',(0,.28,.63),(1.4,.22,1.1),STONE)
 for s in [-1,1]:B('Jamb'+str(s),(s*.61,0,.65),(.26,.73,1.1),STONE)
 for i in range(9):
  a=pi*i/8;B('ArchStone'+str(i),(.48*math.cos(a),-.19,.91+.43*math.sin(a)),(.20,.41,.24),STONE,rot=(0,-math.degrees(a)+90,0),bevel=.018)
 B('Mantel',(0,0,1.58),(1.55,.82,.15),STONE)
 B('Chimney',(0,.18,1.96),(.77,.54,.66),STONE)
 B('FireboxFloor',(0,-.015,.215),(.92,.68,.03),IRON)
def bed():
 frame('Bed',1.48,2.12,.40);B('Base',(0,0,.43),(1.48,2.12,.22))
 for x in [-.69,.69]:
  B('SideRail'+str(x),(x,0,.50),(.10,2.15,.24))
  for y in [-1,1]:
   h=1.08 if y>0 else .63;B('Post'+str(x)+str(y),(x,y,h/2),(.13,.13,h));B('Finial'+str(x)+str(y),(x,y,h+.035),(.15,.15,.08),bevel=.025)
 B('Headboard',(0,1.02,.80),(1.3,.11,.48));B('Footboard',(0,-1.02,.46),(1.3,.11,.30))
 B('Mattress',(0,0,.63),(1.32,1.93,.21),'FABRIC_LINEN',bevel=.07)
 B('Blanket',(0,-.26,.76),(1.34,1.40,.09),'FABRIC_TEAL',bevel=.035)
 B('BlanketSideL',(-.65,-.26,.61),(.055,1.40,.27),'FABRIC_TEAL');B('BlanketSideR',(.65,-.26,.61),(.055,1.40,.27),'FABRIC_TEAL')
 B('Pillow',(0,.69,.81),(1.03,.45,.18),'FABRIC_LINEN',shape='ellipsoid')
def wardrobe():
 frame('Wardrobe',1.18,.60,.12);B('MainBody',(0,0,1.04),(1.18,.60,1.85));B('Cornice',(0,0,2.03),(1.29,.68,.15));B('Plinth',(0,0,.18),(1.24,.64,.14))
 for x in [-.29,.29]:paneldoor('WardrobeDoor'+str(x),(x,-.325,1.08),.55,1.62)
def rug():B('WovenRug',(0,0,.012),(1.3,2,.025),'FABRIC_RUG_RED',bevel=.006,whole=True)
furniture=[('BENCH_001','木製ベンチ',bench),('KITCHEN_COUNTER_001','木製調理台',counter),('HEARTH_001','石造暖炉',hearth),('BED_001','木製ベッド',bed),('WARDROBE_001','木製衣装棚',wardrobe),('RUG_001','織物絨毯',rug)]
def export(path):
 path.parent.mkdir(parents=True,exist_ok=True);props={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties};opts=dict(filepath=str(path),export_format='GLB',export_animations=True,export_extras=True)
 if 'export_animation_mode' in props:opts['export_animation_mode']='NLA_TRACKS'
 bpy.ops.export_scene.gltf(**opts)
 g=gltf_data(path);assert g['meshes'];return g
def meta(id,path,g,domain='object',**extra):
 return dict(assetId=id,domain=domain,status='review_required',approvalRequired=True,registrationReady=False,publicationAllowed=False,sourceMode='reference_structured',inferredFields=['geometry/dimensions from concept, review required'],parts=parts.copy(),physics=[dict(partId=p['id'],shape='box',centerM=p['centerM'],sizeM=p['sizeM'],motionType='static' if domain=='building' else 'dynamic',estimated=True) for p in parts],animations=[a['name'] for a in g.get('animations',[])],glbSha256=digest(path),meshCount=len(g['meshes']),skinCount=len(g.get('skins',[])),**extra)
for id,name,fn in furniture:
 reset();fn();d=root/'generated'/id;d.mkdir(parents=True,exist_ok=True);p=d/'candidate.glb';g=export(p)
 r=refs[id];m=meta(id,p,g,reference=dict(assetId=id,sha256=r['sha256'],interpretation='manual structured draft from generated reference sheet'),name=name)
 js(d/'candidate.json',m)
 # Whole object and component IDs are stable and can be reused in rooms.
 js(d/'structure.json',dict(assetId=id,assemblyId=id+'_ASSY',status='candidate',reviewRequired=True,parts=parts.copy(),sourceModel='candidate.glb'))
 # Register the independent object before any room placement is resolved.
 row=reg.get(id,{'id':id,'name':name,'categoryId':'furniture','activeRevision':None})
 row.update(candidateRevision=digest(p),candidateModel=str(p.relative_to(root)),status='candidate',registrationReady=False,domain='object',viewerEnabled=True,referenceAssetId=id,candidateMetadata=str((d/'candidate.json').relative_to(root)),partDefinition=str((d/'structure.json').relative_to(root)),viewerMaterialId=parts[0]['materialId'])
 reg[id]=row
 if not any(x['id']==id for x in registry['items']):registry['items'].append(row)
 js(root/'registry.json',registry)
 print('OBJECT',id,len(g['meshes']),digest(p))
# House: old anonymous furniture parts are removed from structural parts; references are resolved from registry.
reset();q=json.loads((engine/'building-detail.json').read_text());drop=('table','bench','kitchenCounter','hearth','bed','wardrobe','rug','ceilingLight')
nodes={}
for p in q['parts']:
 if p['id'].startswith(drop):continue
 mid='WOOD_FLOOR_OAK' if p['id'].startswith('floor2') else p['materialId']
 o=B(p['id'],p['centerM'],p['sizeM'],mid,rot=p.get('rotationDeg',[0,0,0]),shape=p.get('shape','box'),bevel=.008)
 if p['id']=='door':
  pivot=bpy.data.objects.new('door',None);bpy.context.collection.objects.link(pivot);pivot.location=p.get('pivotM',p['centerM']);o.name='door_leaf';bpy.context.view_layer.update();world=o.matrix_world.copy();o.parent=pivot;o.matrix_world=world;nodes['door']=pivot
 else:nodes[p['id']]=o
# Actual placement references are relative to building room, with no hidden furniture geometry.
placements=[
 ('R1_TABLE','TABLE_001','R1',[-.70,-.68,0],0),('R1_CHAIR_A','CHAIR_001','R1',[-.70,-1.43,0],180),('R1_CHAIR_B','CHAIR_001','R1',[.20,-.68,0],90),
 ('R1_BENCH','BENCH_001','R1',[-.70,.48,0],0),('R1_COUNTER','KITCHEN_COUNTER_001','R1',[-2.35,2.05,0],90),('R1_HEARTH','HEARTH_001','R1',[-1.35,3.32,0],0),
 ('R2_BED','BED_001','R2',[-1.65,1.1,2.8],0),('R2_WARDROBE','WARDROBE_001','R2',[-1.65,-3.18,2.8],180),('R2_RUG','RUG_001','R2',[-.45,-.65,2.8],0),('R1_LIGHT','CHANDELIER_002','R1',[-.70,-.68,2.72],0)]
instances=[]
for instance,id,room,position,angle in placements:
 p=root/'generated'/id/'candidate.glb';assert p.is_file(),id
 assert id in reg and (reg[id].get('candidateRevision') or reg[id].get('activeRevision')),id
 assert reg[id].get('candidateModel')==str(p.relative_to(root)),id
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p));new=[o for o in bpy.data.objects if o not in before];tops=[o for o in new if not o.parent];mesh=[o for o in new if o.type=='MESH'];assert mesh
 bpy.context.view_layer.update();bounds=[o.matrix_world@Vector(v) for o in mesh for v in o.bound_box];lo=Vector([min(v[i] for v in bounds) for i in range(3)]);hi=Vector([max(v[i] for v in bounds) for i in range(3)])
 origin=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,hi.z if id=='CHANDELIER_002' else lo.z))
 group=bpy.data.objects.new(instance,None);bpy.context.collection.objects.link(group);group.location=position;group.rotation_euler.z=radians(angle);group['objectId']=id;group['roomId']=room;group['sourceSha256']=digest(p)
 bpy.context.view_layer.update()
 for o in tops:
  world=o.matrix_world.copy();o.parent=group;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Translation(-origin)@world
 for o in new:o.name=instance+'__'+o.name
 bpy.context.view_layer.update()
 instances.append(dict(instanceId=instance,objectId=id,roomId=room,floorId='F1' if room=='R1' else 'F2',positionM=position,rotationDeg=[0,0,angle],anchor='ceiling' if id=='CHANDELIER_002' else 'floor',sourceModel=str(p.relative_to(root)),sourceSha256=digest(p),sourceRegistryRevision=reg.get(id,{}).get('candidateRevision') or digest(p),scale=[1,1,1],reviewRequired=True,meshCount=len(mesh)))
 print('PLACE',instance,id,'bounds',list(hi-lo))
# Door is the structural opening component, stays attached to building.
door=nodes['door'];door.rotation_mode='XYZ'
for f,a in [(1,0),(31,-90)]:door.rotation_euler.z=radians(a);door.keyframe_insert('rotation_euler',frame=f)
act=door.animation_data.action;act.name='open_door';tr=door.animation_data.nla_tracks.new();tr.name='open_door';tr.strips.new('open_door',1,act);door.animation_data.action=None
bpy.context.scene.frame_set(1)
d=output/'BUILDING_DETAILED_001';d.mkdir(parents=True,exist_ok=True);p=d/'candidate.glb';g=export(p)
building=q['building'];building['details']['furniture']=sorted({i['objectId'] for i in instances});building['rooms']=[dict(r,objectInstances=[i['instanceId'] for i in instances if i['roomId']==r['id']]) for r in building['rooms']]
m=meta('BUILDING_DETAILED_001',p,g,'building',building=building,reference=q['reference'],assembly=dict(assetId='BUILDING_DETAILED_001',instances=instances,generatedIntrinsicParts=[x['id'] for x in parts]),actions=[dict(id='open_door',actionId='open',targets=['door'],durationSec=1)])
js(d/'candidate.json',m);js(d/'assembly.json',m['assembly'])
print('HOUSE',len(g['meshes']),len(instances),digest(p))
