"""P129 REVIEW: actual Blender curve bevel meshes; preserve P128 facial GLB morph buffers."""
import bpy, numpy as np, math, struct, json, hashlib, sys
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
from math import pi
# NumPy ufuncs accept scalar and vector coordinates.
sin, cos = np.sin, np.cos
args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0]); out=Path(args[1]);out.mkdir(parents=True,exist_ok=True)
expected='df994313d562d522acb5e0f3ce2b6ca80f517f2ff15115aabd077a43ab6e2e40'
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()==expected, 'Wrong P128 source'
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
assert g['nodes'][0]['name']=='world' and len(g['buffers'])==1
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
 return np.ndarray((a['count'],k),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
def append(a,typ='VEC3',index=False,limits=False):
 a=np.asarray(a,dtype='<u4' if index else '<f4');b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(a.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':34963 if index else 34962});q={'bufferView':len(g['bufferViews'])-1,'componentType':5125 if index else 5126,'count':len(a),'type':typ}
 if limits:q.update(min=np.min(a,axis=0).reshape(-1).tolist(),max=np.max(a,axis=0).reshape(-1).tolist())
 g['accessors'].append(q);return len(g['accessors'])-1
def normals(v,f):
 q=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for i in range(3):np.add.at(q,f[:,i],c)
 l=np.linalg.norm(q,axis=1);q/=np.maximum(l[:,None],1e-12);q[l<1e-12]=[0,1,0];return q
def prim(node):return g['meshes'][node['mesh']]['primitives'][0]
def adjust(node,fn):
 p=prim(node);v=read(p['attributes']['POSITION']);f=read(p['indices']).reshape(-1,3);q=fn(v.copy());p['attributes']['POSITION']=append(q,limits=True);p['attributes']['NORMAL']=append(normals(q,f));return float(np.linalg.norm(q-v,axis=1).max()*1000)
root=g['nodes'][0];original=list(root['children']);by={g['nodes'][i]['name']:g['nodes'][i] for i in original}
# Preserve the lip seam, eyes and all sparse morph target accessors. Jaw movement limited to lower jaw.
def jaw(v):
 x,y,z=v.T;w=np.exp(-((y-.051)/.021)**4)*np.clip((z-.025)/.035,0,1)
 w*=1-np.exp(-(x/.026)**4)*np.clip((y-.060)/.012,0,1)
 v[:,2]-=.0014*w;v[:,0]*=1-.017*w;return v
jaw_mm=adjust(by['head_skin'],jaw)
def ear(v):
 x,y,z=v.T;u=(y-.135)/.029;w=(z+.019)/.016;edge=np.clip(1-u*u-w*w,0,1)
 # Moderate concha indentation and helix relief, with original rim/root protected.
 outer=np.clip((np.abs(x)-.062)/.009,0,1);relief=(-.0017*np.exp(-((u+.03)/.38)**2-((w+.07)/.40)**2)+.0009*np.exp(-((np.sqrt(u*u+w*w)-.65)/.16)**2))*edge*outer
 v[:,0]+=np.sign(x)*relief;return v
ear_mm={n:adjust(by[n],ear) for n in ('ear_L','ear_R')}
head=read(prim(by['head_skin'])['attributes']['POSITION'])
# Radial head fit from actual P128 coordinates: orthogonal bins plus nearest fallback.
center=-.009;d=head[:,[0,2]]-[0,center];theta=np.arctan2(d[:,0],d[:,1]);rr=np.linalg.norm(d,axis=1);kdt=KDTree(len(head)*3);meta=[]
for shift in (-2*pi,0,2*pi):
 for a,y,r in zip(theta,head[:,1],rr):
  j=len(meta);meta.append(float(r));kdt.insert(((a+shift)*.065,float(y),0),j)
kdt.balance()
def surface(a,y,offset):
 a=(a+pi)%(2*pi)-pi;y=float(np.clip(y,.10,.2725));near=kdt.find_n((a*.065,y,0),5);w=np.array([1/max(t[2],.00015) for t in near]);r=np.dot(w,[meta[t[1]] for t in near])/w.sum()+offset
 return np.array([r*sin(a),y,center+r*cos(a)])
front=head[head[:,2]>.008];tree=KDTree(len(front))
for i,(x,y,z) in enumerate(front):tree.insert((float(x),float(y),0),i)
tree.balance()
def face(x,y,offset):
 near=tree.find_n((x,y,0),6);w=np.array([1/max(t[2],.00015) for t in near]);z=np.dot(w,[front[t[1],2] for t in near])/w.sum()
 return np.array([x,y,z+offset])
def srgb(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
# Blender native curves with per-point radius and elliptical bevel profile (root to tip).
bpy.ops.wm.read_factory_settings(use_empty=True)
profile=bpy.data.curves.new('flattened strand profile','CURVE');profile.dimensions='2D';sp=profile.splines.new('POLY');sp.points.add(11)
for i,p in enumerate(sp.points):
 a=i*2*pi/12;p.co=(.0036*cos(a),.00155*sin(a),0,1)
sp.use_cyclic_u=True
prof=bpy.data.objects.new('strand_profile',profile);bpy.context.collection.objects.link(prof)
rng=np.random.default_rng(129)
groups={}
def strand(group,coords,width,tip=.015):
 groups.setdefault(group,[]).append((np.asarray(coords),width,tip))
t=np.linspace(0,1,40)
# Thin scalp foundation following the actual head, rather than image-silhouette extrusion.
def hairline(a):
 return .144+.069*max(cos(a),0)**2+.027*max(0,1-abs(cos(a)))
angles=np.linspace(-pi,pi,180,endpoint=False);vv=[]
for u in np.linspace(0,1,54):
 for a in angles:
  y=.272+(hairline(a)-.272)*u;vv.append(surface(a,y,.0015))
ff=[]
for j in range(53):
 for i in range(180):
  a=j*180+i;z=j*180+(i+1)%180;ff.extend([(a,z,a+180),(z,z+180,a+180)])
# Close tiny top ring at crown; cap is intentionally open along hairline.
vv.append([0,.2735,center])
for i in range(180):ff.append((len(vv)-1,(i+1)%180,i))
v=np.asarray(vv);f=np.asarray(ff)
# Keep all original facial nodes and animation channels except obsolete hair nodes.
oldhair=[i for i in original if g['nodes'][i]['name'].startswith('hair_')];root['children']=[i for i in original if i not in oldhair]
for i in oldhair:g['nodes'][i].pop('mesh',None)
for an in g['animations']:an['channels']=[c for c in an['channels'] if c['target']['node'] not in oldhair]
g['animations']=[a for a in g['animations'] if a['channels']]
g['materials'].append({'name':'P129 dark brown hair PBR','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':.48},'doubleSided':True})
mat=len(g['materials'])-1;newnodes=[]
def mesh(name,v,f,c,sway=False,material=mat):
 v=np.asarray(v,'f4');f=np.asarray(f,'u4');c=np.asarray(c,'f4');assert np.isfinite(v).all() and len(f)>0 and f.max()<len(v)
 p={'attributes':{'POSITION':append(v,limits=True),'NORMAL':append(normals(v,f)),'COLOR_0':append(c,'VEC3')},'indices':append(f.ravel(),'SCALAR',True),'material':material,'mode':4}
 m={'name':name,'primitives':[p]};g['meshes'].append(m);i=len(g['nodes']);g['nodes'].append({'name':name,'mesh':len(g['meshes'])-1});root['children'].append(i);newnodes.append(i)
 if sway:
  a=np.clip((.14-v[:,1])/.19,0,1)**2;ds=[]
  for sign in (-1,1):
   dv=np.zeros_like(v);dv[:,0]=sign*.014*a;dv[:,2]=.003*a;ds.append({'POSITION':append(dv)})
  p['targets']=ds;m['weights']=[0,0];m['extras']={'targetNames':['hair_sway_L','hair_sway_R']}
 return i
mesh('hair_scalp_cap',v,f,np.tile(srgb(np.array([.13,.105,.088])),(len(v),1)))
# Sweep layers follow scalp, converge toward the nape. Vary guide roots and offsets.
for j,a in enumerate(np.linspace(-pi,pi,154,endpoint=False)):
 end=hairline(a)+rng.uniform(.002,.013);start=.269-rng.uniform(0,.012)
 yy=start+(end-start)*t;aa=a+(.27*sin(a)+.11)*((1-t)**1.4)
 path=[surface(float(q),float(y),.0035+.002*sin(pi*s)+rng.uniform(0,.00025)) for q,y,s in zip(aa,yy,t)]
 strand('hair_crown_sweep',path,rng.uniform(.76,1.43),.08)
# Forehead curtain locks: irregular lengths, no wide opaque panels; cheek follow using real surface.
for sign in (-1,1):
 for j in range(21):
  x0=sign*(.009+.0016*j);x1=sign*(.017+.0023*j)
  end=.172-.027*(j/20)**1.4+rng.uniform(-.005,.005)
  yy=.250+(end-.250)*t;xx=x0+(x1-x0)*t+sign*.005*np.sin(pi*t)
  path=[face(float(x),float(y),.0055+.003*sin(pi*s)) for x,y,s in zip(xx,yy,t)]
  strand('hair_fringe_L' if sign<0 else 'hair_fringe_R',path,rng.uniform(.65,1.1))
 for j in range(7):
  xx=sign*(.055+.002*j-.006*t);yy=.197-(.074+.002*j)*t
  path=[face(float(x),float(y),.0024+.0009*sin(pi*s)) for x,y,s in zip(xx,yy,t)]
  strand('hair_cheek_L' if sign<0 else 'hair_cheek_R',path,rng.uniform(.36,.68))
# Tie and separately modeled tapered elliptical ponytail; strands continue from root.
for j in range(78):
 a=j*2.399963;rad=math.sqrt((j+.5)/78);length=rng.uniform(.156,.191)
 yy=.135-length*t;spread=1+.55*np.sin(pi*t)
 xx=rad*.009*cos(a)*spread*(1-t**3)+.009*t*t
 zz=-.105-.023*np.sin(pi*t*.72)+rad*.008*sin(a)*spread*(1-t**3)
 strand('hair_ponytail',np.c_[xx,yy,zz],rng.uniform(.65,1.13))
# Evaluate Blender actual bevel meshes. Assign subtle directional color variation per spline object.
counts={};tail=None
for name,locks in groups.items():
 vs=[];fs=[];cs=[];base=0
 for j,(coords,width,tip) in enumerate(locks):
  cv=bpy.data.curves.new(name+'_guide','CURVE');cv.dimensions='3D';cv.resolution_u=8;cv.bevel_mode='OBJECT';cv.bevel_object=prof;cv.use_fill_caps=True
  s=cv.splines.new('POLY');s.points.add(len(coords)-1)
  for u,(p,c) in enumerate(zip(s.points,coords)):
   r=u/(len(coords)-1);p.co=(*map(float,c),1);p.radius=float(width*(tip+(1-tip)*(1-r**2.1))*(.75+.25*sin(pi*r)))
  ob=bpy.data.objects.new(name+'_guide',cv);bpy.context.collection.objects.link(ob)
  dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
  v=np.array([p.co[:] for p in me.vertices]);f=np.array([p.vertices[:] for p in me.loop_triangles],dtype='u4')
  assert len(v) and len(f),'Blender curve evaluation empty'
  rgb=np.clip(np.array([.22,.19,.165])+rng.uniform(-.045,.045),.07,.35)
  vs.append(v);fs.append(f+base);cs.append(np.tile(srgb(rgb),(len(v),1)));base+=len(v)
  ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(cv)
 i=mesh(name,np.concatenate(vs),np.concatenate(fs),np.concatenate(cs),sway=name=='hair_ponytail');counts[name]=len(locks)
 if name=='hair_ponytail':tail=i
# Ring accessory at the tie, not another flat painted strip.
a=np.linspace(0,2*pi,64,endpoint=False);v=np.concatenate([np.c_[.012*np.cos(a),np.full(len(a),y),-.105+.010*np.sin(a)] for y in (.130,.138)])
f=np.array([(i,(i+1)%64,i+64) for i in range(64)]+[((i+1)%64,(i+1)%64+64,i+64) for i in range(64)])
mesh('hair_tie',v,f,np.tile(srgb(np.array([.20,.17,.13])),(len(v),1)))
# The existing face animations remain unchanged; replace only old hair-sway channels.
ti=append(np.array([0,.4,.8,1.2,1.6]),'SCALAR',limits=True);g['bufferViews'][g['accessors'][ti]['bufferView']].pop('target',None);oi=append(np.array([0,0,1,0,0,0,0,1,0,0]),'SCALAR');g['bufferViews'][g['accessors'][oi]['bufferView']].pop('target',None)
g['animations'].append({'name':'Hair_sway','samplers':[{'input':ti,'output':oi,'interpolation':'LINEAR'}],'channels':[{'sampler':0,'target':{'node':tail,'path':'weights'}}]})
g['asset']['generator']='P129 Blender curve bevel review'
# Select active nodes per variant, preserving original node indices and animation bindings.
import copy
def save(var,active):
 h=copy.deepcopy(g);h['nodes'][0]['children']=active;active_set=set(active)
 for i,node in enumerate(h['nodes']):
  if i and i not in active_set:node.pop('mesh',None)
 for a in h['animations']:a['channels']=[c for c in a['channels'] if c['target']['node'] in active_set]
 h['animations']=[a for a in h['animations'] if a['channels']]
 used=sorted({h['nodes'][i]['mesh'] for i in active});remap={m:i for i,m in enumerate(used)}
 h['meshes']=[h['meshes'][i] for i in used]
 for i in active:h['nodes'][i]['mesh']=remap[h['nodes'][i]['mesh']]
 h['buffers'][0]['byteLength']=len(b);j=json.dumps(h,separators=(',',':')).encode();j+=b' '*(-len(j)%4);bb=b+b'\0'*(-len(b)%4)
 p=out/f'Shion_P129_{var}.glb';p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bb),b'BIN\0')+bb)
 return {'bytes':p.stat().st_size,'meshes':len(used),'animations':len(h['animations']),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
active=root['children'];results={'REVIEW':save('REVIEW',active),'BALD':save('BALD',[i for i in active if i not in newnodes]),'HAIR':save('HAIR',newnodes)}
(out/'audit.json').write_text(json.dumps({'blender':bpy.app.version_string,'input_sha256':expected,'jaw_max_mm':jaw_mm,'ear_max_mm':ear_mm,'guide_counts':counts,'facial_morph_accessors_preserved':True,'assets':results,'releaseApproved':False,'limitations':'Manual guide design, not calibrated multiview reconstruction. Ear is local relief only; continuous collision and appearance unapproved.'},indent=2))
print(results, flush=True)
