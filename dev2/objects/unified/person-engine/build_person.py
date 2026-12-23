"""DEV2 original character candidate. CC0 MakeHuman body/rig/weights; independent original costume & motions."""
import bpy, json, math, sys, hashlib, struct, random, os, re
import numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
from math import pi, sin, cos
root=Path(__file__).resolve().parents[2];src=Path(__file__).resolve().parent/'sources'/'makehuman'
correction=os.environ.get('DEV2_FACE_CORRECTION')
envelope=os.environ.get('DEV2_EXPERIMENTAL_ENVELOPE')
if envelope and correction: raise ValueError('choose one correction mode')
asset_id=os.environ.get('DEV2_PERSON_ASSET_ID') or ('PERSON_ENVELOPE_EXPERIMENT_001' if envelope else ('PERSON_STRATEGIST_003' if correction else 'PERSON_STRATEGIST_002'))
if not re.fullmatch(r'[A-Z0-9_]+',asset_id):raise ValueError('invalid person asset ID')
reference_id=os.environ.get('DEV2_PERSON_REFERENCE_ID','PERSON_REF_001')
if not re.fullmatch(r'[A-Z0-9_]+',reference_id):raise ValueError('invalid reference ID')
reference_manifest=os.environ.get('DEV2_PERSON_REFERENCE_MANIFEST')
if reference_manifest:
 reference=json.loads(Path(reference_manifest).read_text());assert reference['referenceAssetId']==reference_id
 reference_sha=hashlib.sha256(Path(reference_manifest).read_bytes()).hexdigest()
else:
 reference_sha=hashlib.sha256((root/'references'/reference_id/'reference.png').read_bytes()).hexdigest()
 reference={'referenceAssetId':reference_id,'fourDirectionComplete':False,'reviewRequired':True}
out=Path(os.environ.get('DEV2_PERSON_OUTPUT_ROOT',str(root/'generated')))/asset_id
if (correction or envelope) and out.exists(): raise ValueError('corrected candidate output already exists')
out.mkdir(parents=True,exist_ok=True)
rig=json.loads((src/'default.mhskel').read_text());weights=json.loads((src/'default_weights.mhw').read_text())['weights']
vs=[];uvs=[];faces=[];grp=''
for l in (src/'base.obj').read_text().splitlines():
 if l.startswith('v '):vs.append(list(map(float,l.split()[1:])))
 elif l.startswith('vt '):uvs.append(list(map(float,l.split()[1:3])))
 elif l.startswith('g '):grp=l[2:]
 elif l.startswith('f ') and grp=='body':
  faces.append([(int(v.split('/')[0])-1,int(v.split('/')[1])-1) for v in l.split()[1:]])
v=np.array(vs,dtype=float)
for l in (src/'adult-male.target').read_text().splitlines():
 if l and not l.startswith('#'):
  j,*d=l.split();v[int(j)]+=np.array(d,dtype=float)
if correction:
 payload=json.loads(Path(correction).read_text())
 if payload.get('identityReviewed') is not True or payload.get('approved') is not True: raise ValueError('reviewed correction required')
 if payload.get('baseSha256')!=hashlib.sha256((src/'base.obj').read_bytes()).hexdigest() or payload.get('targetSha256')!=hashlib.sha256((src/'adult-male.target').read_bytes()).hexdigest(): raise ValueError('source mismatch')
 for key,delta in payload['offsets'].items():
  i=int(key);d=np.asarray(delta,dtype=float)
  if i<0 or i>=len(v) or d.shape!=(3,) or not np.isfinite(d).all() or np.linalg.norm(d)>.05: raise ValueError('invalid native correction')
  v[i]+=d
if envelope:
 sys.path.insert(0,str(Path(__file__).resolve().parent))
 from envelope_deform import deform
 payload=json.loads(Path(envelope).read_text())
 v=deform(v,payload['outfit'],experimental=True)
used=sorted({i for f in faces for i,t in f});floor=v[used,1].min();scale=1.75/(v[used,1].max()-floor)
xyz=np.column_stack((v[:,0]*scale,-v[:,2]*scale,(v[:,1]-floor)*scale))
bodyMin,bodyMax=xyz[used].min(0),xyz[used].max(0)
norm=np.zeros_like(xyz)
for f in faces:
 a,b,c=[xyz[i] for i,t in f[:3]];n=np.cross(b-a,c-a)
 for i,t in f:norm[i]+=n
norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9)
# Bone centers derived from the morphed original helper vertex IDs.
joints={k:Vector(xyz[ids].mean(0)) for k,ids in rig['joints'].items()}
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.fps=30
arm=bpy.data.armatures.new('Human_163');a=bpy.data.objects.new('DEV2_Human_Rig',arm);scene.collection.objects.link(a)
bpy.context.view_layer.objects.active=a;a.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for k,b in rig['bones'].items():
 bone=arm.edit_bones.new(k);bone.head=joints[b['head']];bone.tail=joints[b['tail']]
 if bone.length<.001:bone.tail=bone.head+Vector((0,0,.002))
 plane=rig['planes'].get(b['rotation_plane'])
 if plane:
  p,q,r=[joints[x] for x in plane];n=(q-p).cross(r-p)
  if n.length>.000001:bone.align_roll(n)
for k,b in rig['bones'].items():
 if b['parent']:arm.edit_bones[k].parent=arm.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT')
# Official vertex weights, normalized to four influences. All visible anatomy/garments inherit source weights.
by={}
for k,l in weights.items():
 for i,w in l:
  if w>0:by.setdefault(i,[]).append((k,w))
def weight_mesh(ob,ids=None,fixed=None,allweights=None):
 n=len(ob.data.vertices);groups={}
 for j in range(n):
  ws=([(fixed,1)] if fixed else (allweights[j] if allweights is not None else by.get(ids[j],[])))
  ws=sorted(ws,key=lambda q:q[1],reverse=True)[:4]
  if not ws:ws=[('root',1)]
  den=sum(w for k,w in ws)
  for k,w in ws:
   if k not in groups:groups[k]=ob.vertex_groups.new(name=k)
   groups[k].add([j],w/den,'REPLACE')
 mod=ob.modifiers.new('Skin','ARMATURE');mod.object=a;ob.parent=a
 for p in ob.data.polygons:p.use_smooth=True
 return ob
material={}
def mat(id,col,rough=.65,metal=0):
 m=bpy.data.materials.new(id);m.use_nodes=True;s=m.node_tree.nodes.get('Principled BSDF');s.inputs['Base Color'].default_value=(*col,1);s.inputs['Roughness'].default_value=rough;s.inputs['Metallic'].default_value=metal
 if id=='SKIN_WARM_DRAFT':s.inputs['Subsurface Weight'].default_value=.07
 material[id]=m;return m
mat('SKIN_WARM_DRAFT',(.52,.31,.22),.5)
mat('HAIR_CHARCOAL',(.015,.014,.017),.60);mat('HAIR_HIGHLIGHT',(.027,.025,.031),.58)
mat('FABRIC_NAVY_COAT',(.014,.022,.032),.83)
mat('FABRIC_DARK_TROUSER',(.045,.047,.051),.87)
mat('LEATHER_DARK',(.065,.044,.032),.58)
mat('METAL_BRASS',(.55,.29,.065),.36,.72)
mat('METAL_STEEL',(.35,.40,.44),.26,.9)
mat('FABRIC_LINEN',(.55,.53,.45),.85)
mat('EYE_WHITE',(.74,.71,.64),.3);mat('EYE_IRIS',(.050,.065,.075),.28);mat('EYE_PUPIL',(.008,.009,.01),.24);mat('LIP_MUTED',(.38,.15,.12),.52)
mat('BOOK_LEATHER',(.16,.07,.035),.65)
parts=[]
def report(ob,id,group,method,source_ids=None):
 ob['partId']=id;ob['partGroup']=group;parts.append(dict(id=id,nodeName=ob.name,groupId=group,materialIds=[m.name for m in ob.data.materials],vertexCount=len(ob.data.vertices),meshFaceCount=len(ob.data.polygons),method=method,sourceVertexIds=source_ids or [],jointIds=[g.name for g in ob.vertex_groups],reviewRequired=True))
def bodypart(id,group,fl,mid,offset=0):
 if not fl:return
 ids=sorted({i for f in fl for i,t in f});ix={i:j for j,i in enumerate(ids)};mesh=bpy.data.meshes.new(id+'Mesh');mesh.from_pydata([xyz[i]+norm[i]*offset for i in ids],[],[[ix[i] for i,t in f] for f in fl]);mesh.update();ob=bpy.data.objects.new(id,mesh);scene.collection.objects.link(ob);ob.data.materials.append(material[mid]);uv=mesh.uv_layers.new(name='UVMap')
 for poly,f in zip(mesh.polygons,fl):
  for li,(_,t) in zip(poly.loop_indices,f):uv.data[li].uv=uvs[t]
 weight_mesh(ob,ids);report(ob,id,group,'CC0 source topology with morph + exact inherited weights',ids);return ob
regions={k:[] for k in ['head','neck','jacket','sleeves','gloves','trousers','boots','inner','haircap']}
# Anatomical face patches are semantic vertex regions, not disconnected fake features.
faceRegions={k:set() for k in ['eyes','eyelids','nose','lips','ears','eyebrows']}
for f in faces:
 pts=xyz[[i for i,t in f]];x,y,z=pts.mean(0);ax=abs(x)
 if z>1.515:
  reg='head'
  if y<-.075 and 1.625<z<1.69 and .012<ax<.071:faceRegions['eyes'].update(i for i,t in f)
  if y<-.09 and 1.64<z<1.70:faceRegions['eyelids'].update(i for i,t in f)
  if y<-.09 and ax<.026 and 1.59<z<1.67:faceRegions['nose'].update(i for i,t in f)
  if y<-.085 and ax<.038 and 1.56<z<1.61:faceRegions['lips'].update(i for i,t in f)
  if ax>.066 and 1.56<z<1.68:faceRegions['ears'].update(i for i,t in f)
  if y<-.07 and 1.68<z<1.704:faceRegions['eyebrows'].update(i for i,t in f)
 elif z>1.435 and ax<.09:reg='neck'
 elif ax>.39 and z>0.89:reg='gloves'
 elif ax>.215 and z>.96:reg='sleeves'
 elif z<.34:reg='boots'
 elif z<.93:reg='trousers'
 else:reg='jacket'
 regions[reg].append(f)
 if z>1.700 or (z>1.635 and y>-.035 and ax<.09) or (z>1.67 and y>-.11):
  if z>1.58:regions['haircap'].append(f)
for id,group,reg,mid,off in [('HEAD_SKIN','head','head','SKIN_WARM_DRAFT',0),('NECK_SKIN','neck','neck','SKIN_WARM_DRAFT',0),('COAT_TORSO','clothing','jacket','FABRIC_NAVY_COAT',.013),('COAT_SLEEVES','clothing','sleeves','FABRIC_NAVY_COAT',.010),('GLOVES','equipment','gloves','LEATHER_DARK',.005),('TROUSERS','clothing','trousers','FABRIC_DARK_TROUSER',.009),('BOOTS','equipment','boots','LEATHER_DARK',.012),('HAIR_CAP','hair','haircap','HAIR_CHARCOAL',.010)]:bodypart(id,group,regions[reg],mid,off)
def meshpart(id,group,verts,fac,mid,fixed=None,ws=None):
 mesh=bpy.data.meshes.new(id+'Mesh');mesh.from_pydata(verts,[],fac);mesh.update();ob=bpy.data.objects.new(id,mesh);scene.collection.objects.link(ob);mesh.materials.append(material[mid]);weight_mesh(ob,fixed=fixed,allweights=ws);report(ob,id,group,'original procedural fitted part');return ob
def sphere(id,group,c,s,mid,bone,seg=24):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=12,radius=1,location=c);ob=bpy.context.object;ob.name=id;ob.scale=s;bpy.ops.object.transform_apply(location=True,rotation=False,scale=True);ob.data.materials.append(material[mid]);weight_mesh(ob,fixed=bone);report(ob,id,group,'original fitted geometry');return ob
def cube(id,group,c,s,mid,bone,bevel=.005):
 bpy.ops.mesh.primitive_cube_add(size=1,location=c);ob=bpy.context.object;ob.name=id;ob.scale=s;bpy.ops.object.transform_apply(location=True,rotation=False,scale=True);ob.data.materials.append(material[mid]);mod=ob.modifiers.new('Bevel','BEVEL');mod.width=min(bevel,min(s)*.2);mod.segments=2;weight_mesh(ob,fixed=bone);report(ob,id,group,'original fitted geometry');return ob
def tube(id,group,path,radii,mid,bone,segments=8):
 verts=[];fac=[]
 for i,(p,r) in enumerate(zip(path,radii)):
  p=Vector(p);t=Vector(path[min(i+1,len(path)-1)])-Vector(path[max(0,i-1)]);t.normalize();side=t.cross(Vector((0,1,0)))
  if side.length<.01:side=t.cross(Vector((1,0,0)))
  side.normalize();up=t.cross(side).normalized()
  for k in range(segments):
   w=2*pi*k/segments;verts.append(tuple(p+side*cos(w)*r+up*sin(w)*r*.7))
 for i in range(len(path)-1):
  for k in range(segments):a=i*segments+k;b=i*segments+(k+1)%segments;fac.append((a,b,b+segments,a+segments))
 fac.extend([tuple(reversed(range(segments))),tuple((len(path)-1)*segments+k for k in range(segments))])
 return meshpart(id,group,verts,fac,mid,fixed=bone)
for side in ['L','R']:
 center=joints[rig['bones']['eye.'+side]['head']];print('EYE',side,list(center))
 sphere('EYEBALL_'+side,'eyes',center,(.013,.013,.013),'EYE_WHITE','eye.'+side)
 sphere('IRIS_'+side,'eyes',center+Vector((0,-.0118,0)),(.006,.0023,.006),'EYE_IRIS','eye.'+side)
 sphere('PUPIL_'+side,'eyes',center+Vector((0,-.0137,0)),(.0028,.001,.0028),'EYE_PUPIL','eye.'+side)
# Hair tapered locks along forehead and silhouette; geometry rather than projected hair strips.
random.seed(2026)
# Side swept individual locks from top of skull to visible forehead, measured front -Y.
for i in range(24):
 x=-.073+i*.0064;side=-1 if i<15 else 1
 endx=x+side*(.012+.012*random.random());endz=1.675-.022*(1-abs(x)/.075)+.013*random.random()
 topx=x*.70;topz=1.741+.019*(1-abs(x)/.075)
 path=[(topx,-.042,topz),(x*.83,-.103,topz-.002),(x,-.158,1.711),(endx,-.167,endz)]
 tube('HAIR_LOCK_%02d'%i,'hair',path,[.007,.011,.010,.0010],'HAIR_HIGHLIGHT' if i%5==0 else 'HAIR_CHARCOAL','head',9)
for i in range(14):
 side=-1 if i<7 else 1;u=i%7;x=side*(.050+u*.005)
 tube('HAIR_SIDE_%02d'%i,'hair',[(x*.70,-.015,1.738),(x,-.031,1.704),(x*1.05,-.061,1.675),(x*.95,-.077,1.618+u*.007)],[.008,.011,.010,.0008],'HAIR_HIGHLIGHT' if i%5==0 else 'HAIR_CHARCOAL','head')
for side in [-1,1]:
 tube('EYEBROW_'+str(side),'eyebrows',[(side*.009,-.158,1.671),(side*.027,-.160,1.677),(side*.050,-.151,1.671),(side*.062,-.138,1.666)],[.002,.003,.0025,.0005],'HAIR_CHARCOAL','head')
# Structured collar hides the seam between anatomical neck and fitted upper garment.
verts=[];fac=[]
for z,rx,ry in [(1.423,.087,.075),(1.485,.076,.066),(1.51,.063,.060)]:
 for i in range(24):
  ang=i*2*pi/24;verts.append((rx*cos(ang),-.024+ry*sin(ang),z))
for k in range(2):
 for i in range(24):j=k*24+i;j2=k*24+(i+1)%24;fac.append((j,j2,j2+24,j+24))
meshpart('HIGH_COLLAR','clothing',verts,fac,'FABRIC_NAVY_COAT',fixed='neck01')
for side in [-1,1]:
 tube('COLLAR_TRIM_'+str(side),'decoration',[(side*.065,-.074,1.51),(side*.076,-.088,1.47),(side*.085,-.094,1.423)],[.0027,.0027,.003],'METAL_BRASS','neck01')
# Long divided coat tails and cape, original geometry with body/leg weights.
def cloth_surface(id,group,verts,faces,mid,ws):
 return meshpart(id,group,verts,faces,mid,ws=ws)
for side in [-1,1]:
 verts=[];fac=[];ws=[]
 for row,(z,r) in enumerate([(1.02,.14),(.88,.18),(.72,.22),(.53,.27),(.39,.29)]):
  for col in range(11):
   theta=(-pi*.08+pi*1.14*col/10)*side
   x=sin(theta)*r;y=-cos(theta)*(.08+.05*row/4)+.012
   verts.append((x,y,z));w=min(.68,row*.16);ws.append([('spine04',1-w),('upperleg02.'+('L' if side>0 else 'R'),w)])
 for i in range(4):
  for j in range(10):a0=i*11+j;fac.append((a0,a0+1,a0+12,a0+11))
 cloth_surface('COAT_TAIL_'+str(side),'clothing',verts,fac,'FABRIC_NAVY_COAT',ws)
 # Vertical brass piping follows cloth edge and attaches to pelvis; cloth physics later.
 tube('COAT_GOLD_'+str(side),'decoration',[(side*.075,-.115,1.37),(side*.031,-.111,1.15),(side*.041,-.094,1.03)],[.004,.0036,.0035],'METAL_BRASS','spine01')
verts=[];fac=[];ws=[]
for r,(z,width,back) in enumerate([(1.45,.23,.085),(1.32,.27,.15),(1.08,.29,.18),(.80,.31,.22),(.52,.35,.24),(.37,.37,.30)]):
 for j in range(17):
  t=j/16*2-1;verts.append((t*width,back+(.018+.03*r/5)*cos(t*pi*4)+.035*(1-t*t),z));ws.append([('spine01',max(.26,1-r*.12)),('spine03',min(.74,r*.12))])
for i in range(5):
 for j in range(16):n=i*17+j;fac.append((n,n+1,n+18,n+17))
cloth_surface('CAPE','clothing',verts,fac,'FABRIC_NAVY_COAT',ws)
for side in [-1,1]:
 tube('CAPE_TRIM_'+str(side),'decoration',[(side*.23,.085,1.45),(side*.27,.15,1.32),(side*.29,.18,1.08),(side*.31,.22,.80),(side*.35,.24,.52),(side*.37,.30,.37)],[.0035]*6,'METAL_BRASS','spine01')
 # shoulder armor, positioned at actual upperarm joint
 k='upperarm01.'+('L' if side>0 else 'R');p=joints[rig['bones'][k]['head']]
 sphere('SHOULDER_'+str(side),'armor',p+Vector((side*.015,0,.02)),(.073,.070,.046),'LEATHER_DARK',k)
 sphere('SHOULDER_TRIM_'+str(side),'armor',p+Vector((side*.015,-.045,.026)),(.063,.022,.026),'METAL_BRASS',k)
# Belt, pouch, book; separately addressable registered components.
tube('BELT','equipment',[(.14*cos(i*pi/8),.082*sin(i*pi/8),.99) for i in range(17)],[.017]*17,'LEATHER_DARK','spine04')
cube('BELT_BUCKLE','equipment',(0,-.097,.99),(.065,.018,.045),'METAL_BRASS','spine04')
cube('POUCH','equipment',(.13,-.075,.93),(.09,.05,.12),'BOOK_LEATHER','spine04')
cube('BOOK','equipment',(-.13,-.055,.91),(.11,.045,.15),'BOOK_LEATHER','spine04')
cube('BOOK_CLASP','equipment',(-.13,-.081,.91),(.095,.01,.018),'METAL_BRASS','spine04')
# Sword equipped in right hand, independently addressable. Forward direction follows grip bone.
hand=joints[rig['bones']['wrist.R']['tail']]
tube('SWORD_HILT','weapon',[tuple(hand+Vector((0,0,-.055))),tuple(hand+Vector((0,0,.08)))],[.014,.014],'LEATHER_DARK','wrist.R')
cube('SWORD_GUARD','weapon',hand+Vector((0,0,.083)),(.15,.025,.022),'METAL_BRASS','wrist.R')
verts=[tuple(hand+Vector((x,y,z))) for x,y,z in [(-.021,-.004,.095),(.021,-.004,.095),(.017,0,.65),(0,0,.73),(-.017,0,.65),(-.021,.004,.095),(.021,.004,.095)]]
meshpart('SWORD_BLADE','weapon',verts,[(0,1,2,3,4),(5,4,3,2,6),(0,5,6,1)],'METAL_STEEL',fixed='wrist.R')
# Pose authored with rest-to-target global direction transforms, original keyframes.
bpy.context.view_layer.update()
from mathutils import Matrix
def pointbone(name,direction):
 pb=a.pose.bones[name];bone=pb.bone;rest=bone.matrix_local.to_quaternion();d=rest@Vector((0,1,0));t=Vector(direction).normalized();desired=d.rotation_difference(t)@rest
 parent=pb.parent
 base=(parent.matrix.to_quaternion()@parent.bone.matrix_local.to_quaternion().inverted()@rest) if parent else rest
 pb.rotation_mode='QUATERNION';pb.rotation_quaternion=base.inverted()@desired;bpy.context.view_layer.update()
def pose(mode,phase):
 for pb in a.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=(1,0,0,0);pb.location=(0,0,0)
 bpy.context.view_layer.update();swing=sin(phase*2*pi)
 # Left/right bone targets chosen for readable RPG combat posture, not full IK.
 dirs={'upperarm02.L':(.23,-.60,-.74),'lowerarm01.L':(.05,-.95,.28),'lowerarm02.L':(.05,-.95,.28),'upperarm02.R':(-.35,-.60,-.68),'lowerarm01.R':(-.05,-.88,.44),'lowerarm02.R':(-.05,-.88,.44),
 'upperleg02.L':(.05,-.16,-1),'lowerleg01.L':(0,.16,-1),'lowerleg02.L':(0,.08,-1),'upperleg02.R':(-.05,.12,-1),'lowerleg01.R':(0,.24,-1),'lowerleg02.R':(0,.15,-1)}
 if mode in ['idle','walk','run']:
  arm_swing=.22*swing if mode!='idle' else 0
  dirs.update({'upperarm02.L':(.12,arm_swing,-1),'lowerarm01.L':(.03,arm_swing-.06,-1),'lowerarm02.L':(.03,arm_swing-.06,-1),
               'upperarm02.R':(-.12,-arm_swing,-1),'lowerarm01.R':(-.03,-arm_swing-.06,-1),'lowerarm02.R':(-.03,-arm_swing-.06,-1)})
 if mode in ['walk','run','combat_walk']:
  f=(.35 if mode=='walk' else .52)*swing
  dirs.update({'upperleg02.L':(.05,f,-1),'upperleg02.R':(-.05,-f,-1),'lowerleg01.L':(0,max(0,-f)*.9+.08,-1),'lowerleg01.R':(0,max(0,f)*.9+.08,-1)})
 elif mode in ['slash_down','slash_diag','thrust','jump_slash','parry']:
  t=sin(phase*pi);dirs['upperarm02.R']=(-.42*(1-t),-.30-.60*t,.65-1.12*t if mode!='thrust' else -.25+.22*t)
  dirs['lowerarm01.R']=(-.05,-.5-.5*t,.85-1.1*t if mode!='thrust' else -.10)
  dirs['lowerarm02.R']=dirs['lowerarm01.R'];dirs['upperarm02.L']=(.33,-.78,-.3)
 elif mode=='sword_guard':
  dirs.update({'upperarm02.R':(-.28,-.85,-.35),'lowerarm01.R':(.25,-.32,.94),'lowerarm02.R':(.25,-.32,.94),'upperarm02.L':(.30,-.8,-.4),'lowerarm01.L':(-.2,-.25,.95),'lowerarm02.L':(-.2,-.25,.95)})
 elif mode in ['arena_evade','hit_react','down','recover']:
  t=sin(phase*pi);a.pose.bones['root'].location=(.10*t if mode=='arena_evade' else 0,0,-.12*t)
  for side,m in [('L',1),('R',-1)]:dirs['upperleg02.'+side]=(m*.22,-.35*t,-1);dirs['lowerleg01.'+side]=(0,.40*t,-1)
  a.pose.bones['spine02'].rotation_quaternion=Quaternion((1,0,0),-.4*t)
 elif mode in ['draw_sword','sheathe_sword']:
  t=sin(phase*pi);dirs['upperarm02.R']=(-.35,-.28,-.8);dirs['lowerarm01.R']=(.4*t,-.55,.58);dirs['lowerarm02.R']=dirs['lowerarm01.R']
 for k,d in dirs.items():pointbone(k,d)
 if mode in ['idle','combat_idle']:a.pose.bones['spine01'].rotation_quaternion=Quaternion((0,0,1),.025*swing)
clips=[('idle',1.6),('combat_idle',1.6),('combat_walk',1.0),('walk',1.0),('run',.75),('slash_down',.9),('slash_diag',.7),('thrust',.65),('sword_guard',1),('parry',.65),('arena_evade',.7),('hit_react',.7),('down',1.2),('recover',1),('draw_sword',1.0),('sheathe_sword',1.0),('jump_slash',1.0)]
master_actions={x['id']:x for x in json.loads((Path(__file__).resolve().parents[2]/'action-master.json').read_text())['actions']}
assert all(master_actions.get(name,{}).get('clipBinding')==name for name,_ in clips), 'person clip is not bound by canonical action master'
animated=['root','spine01','spine02','upperarm02.L','lowerarm01.L','lowerarm02.L','upperarm02.R','lowerarm01.R','lowerarm02.R','upperleg02.L','lowerleg01.L','lowerleg02.L','upperleg02.R','lowerleg01.R','lowerleg02.R']
for name,duration in clips:
 for i in range(5):
  frame=1+round(duration*30*i/4);pose(name,i/4)
  for k in animated:
   pb=a.pose.bones[k];pb.keyframe_insert('rotation_quaternion',frame=frame,group=k);pb.keyframe_insert('location',frame=frame,group=k)
 action=a.animation_data.action;action.name=name;tr=a.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,action);a.animation_data.action=None
# Export rest pose and actual skin/animation tracks. All parts registered separately in metadata.
for pb in a.pose.bones:pb.rotation_quaternion=(1,0,0,0);pb.location=(0,0,0)
scene.frame_set(1);bpy.ops.export_scene.gltf(filepath=str(out/'candidate.glb'),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_extras=True)
raw=(out/'candidate.glb').read_bytes();g=json.loads(raw[20:20+struct.unpack('<I',raw[12:16])[0]]);names=[a['name'] for a in g.get('animations',[])];assert set(x[0] for x in clips)<=set(names),(names,clips)
assert len(g['skins'][0]['joints'])>=100
doc=dict(schemaVersion=2,assetId=asset_id,referenceAssetId=reference_id,referenceSha256=reference_sha,referenceIntake=reference,source='MakeHuman CC0 body and default weights, new DEV2 original garments/hair/weapon/motions',heightM=1.75,bodyMorph='adult male draft; facial identity not reconstructed',parts=parts,faceRegions={k:dict(partGroup=k,sourceVertexIds=sorted(v),binding='HEAD_SKIN; region definition, not separate disconnected mesh',reviewRequired=True) for k,v in faceRegions.items()},boneDefinitions=[dict(id=k,parentId=b['parent'],restHeadM=list(joints[b['head']]),restTailM=list(joints[b['tail']])) for k,b in rig['bones'].items()],jointCount=len(g['skins'][0]['joints']),animations=names,reviewRequired=True,approvalGranted=False)
(out/'parts.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
meta=dict(assetId=doc['assetId'],domain='person',status='review_required',approvalRequired=True,registrationReady=False,publicationAllowed=False,sourceMode='new_dev2_cc0_anatomical_rig',glbSha256=hashlib.sha256(raw).hexdigest(),meshCount=len(g['meshes']),skinCount=len(g['skins']),jointCount=doc['jointCount'],animations=names,partsManifest='parts.json',reference=dict(assetId=doc['referenceAssetId'],sha256=doc['referenceSha256'],interpretation='reference-inspired draft; no facial likeness approval',intake=reference),inferredFields=['face identity, clothing fit, hair, motion contacts, material, equipment placement'],motionQuality='authored direction poses; no contact IK or gameplay approval')
(out/'candidate.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('PERSON',len(parts),'parts',doc['jointCount'],'bones',len(names),'clips',meta['glbSha256'])
