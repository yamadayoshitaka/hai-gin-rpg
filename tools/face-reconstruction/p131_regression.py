"""P131 local regression on exact P130 GLB. Blender native curves. Preserve facial animation data."""
import bpy, numpy as np, json, struct, sys, hashlib, math
from pathlib import Path
from mathutils.kdtree import KDTree
from math import pi
sin,cos=np.sin,np.cos
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
raw=src.read_bytes();expected='6d4c24c9b576c7d38d94e26b58784e6eeb4387dd3db5446d4bfa9c10fe5fac73'
assert hashlib.sha256(raw).hexdigest()==expected
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);initial=bytes(b)
assert g['nodes'][0]['name']=='world'
root=g['nodes'][0];by={g['nodes'][i]['name']:g['nodes'][i] for i in root['children']}
def prim(name):return g['meshes'][by[name]['mesh']]['primitives'][0]
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
 return np.ndarray((a['count'],k),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
def append(a,typ='VEC3',index=False,limits=False):
 a=np.asarray(a,dtype='<u4' if index else '<f4');b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(a.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':34963 if index else 34962})
 q={'bufferView':len(g['bufferViews'])-1,'componentType':5125 if index else 5126,'count':len(a),'type':typ}
 if limits:q.update(min=np.min(a,axis=0).reshape(-1).tolist(),max=np.max(a,axis=0).reshape(-1).tolist())
 g['accessors'].append(q);return len(g['accessors'])-1
def normals(v,f):
 q=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for i in range(3):np.add.at(q,f[:,i],c)
 l=np.linalg.norm(q,axis=1);q/=np.maximum(l[:,None],1e-12);q[l<1e-12]=[0,1,0];return q
def position(name):return read(prim(name)['attributes']['POSITION'])
def color(name):return read(prim(name)['attributes']['COLOR_0'])
def setpos(name,v):
 p=prim(name);f=read(p['indices']).reshape(-1,3);p['attributes']['POSITION']=append(v,limits=True);p['attributes']['NORMAL']=append(normals(v,f))
def setcolor(name,c):prim(name)['attributes']['COLOR_0']=append(c,'VEC4' if c.shape[1]==4 else 'VEC3')
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
head=position('head_skin');hc=color('head_skin');hcnew=hc.copy()
def tree2(p):
 tree=KDTree(len(p))
 for i,(y,z) in enumerate(p):tree.insert((float(y),float(z),0),i)
 tree.balance();return tree
def query(tree,vals,q,k=6):
 hit=tree.find_n((float(q[0]),float(q[1]),0),k);w=np.array([1/max(t[2],.0003)**2 for t in hit]);return np.average(vals[[t[1] for t in hit]],axis=0,weights=w)
ear_report={}
# The old separate ellipsoid carried identical ear texture on both hemispheres.
# Keep the outer relief, pull the medial hemisphere inside the actual head and blend the underlying duplicate color.
for sign,name in [(-1,'ear_L'),(1,'ear_R')]:
 side=head[:,0]*sign>.030
 a=head[side];ac=hc[side];at=tree2(a[:,1:])
 ey,ez=.135,-.019
 rad=np.sqrt(((a[:,1]-ey)/.030)**2+((a[:,2]-ez)/.018)**2)
 # Local skin ring, not the opposite ear or face.
 ring=(rad>1.35)&(rad<2.15)&(a[:,1]>.088)&(a[:,1]<.187)&(a[:,2]<.010)&(a[:,2]>-.065)
 assert ring.sum()>60
 rt=tree2(a[ring,1:]);rc=ac[ring]
 # Make original head ear color disappear under the real ear; taper the repair to zero at outer edge.
 ids=np.where(side)[0];mask=(rad<1.32)&(a[:,2]<.008)
 for j in np.flatnonzero(mask):
  w=smooth((1.32-rad[j])/.32)
  fill=query(rt,rc,a[j,1:],12)
  hcnew[ids[j]]=hc[ids[j]]*(1-w)+fill*w
 ev=position(name);ec=color(name);nv=ev.copy();nc=ec.copy()
 x=ev[:,0]*sign;y=ev[:,1];z=ev[:,2]
 er=np.sqrt(((y-ey)/.029)**2+((z-ez)/.016)**2)
 # Relative projected position identifies the two sheets; actual head fit is measured per vertex.
 hx=np.array([query(at,a[:,0]*sign,q,6) for q in ev[:,1:]])
 skin=np.array([query(rt,rc,q,8) for q in ev[:,1:]])
 outer=x>=.068
 # The edge joins the skin at anterior root; rear rim retains modest anatomical lift.
 rear=smooth((-z-.004)/.024)
 edgegap=.0005+.0019*rear
 edge=hx+edgegap
 medial=hx-.0012+(edgegap+.0012)*smooth((er-.73)/.27)
 # Blend the outer side toward a bounded helix. Limit protrusion to 10.5 mm.
 oldgap=np.clip(x-hx,.0005,.0105)
 shell=edge+np.maximum(0,oldgap-edgegap)*smooth((1-er)/.20)
 target=np.where(outer,shell,medial)
 # Maintain seam continuity at ellipsoid equator.
 equator=smooth(np.abs(x-.068)/.0013)
 target=edge*(1-equator)+target*equator
 nv[:,0]=sign*target
 blend=np.where(outer,.18*smooth((er-.78)/.22),1-.12*smooth((er-.86)/.14))
 nc=ec*(1-blend[:,None])+skin*blend[:,None]
 setpos(name,nv);setcolor(name,nc)
 interior=(~outer)&(er<.72)&(np.abs(x-.068)>.0013)
 before=int(np.sum((x-hx>.0003)&interior));after=int(np.sum((target-hx>.0003)&interior))
 assert interior.sum()>100 and after==0 and before>after
 ear_report[name]={'medial_exposed_vertices_before':before,'medial_exposed_vertices_after':after,'local_roi_vertices':int(interior.sum()),'head_color_repaired_vertices':int(mask.sum()),'max_protrusion_before_mm':float((x-hx).max()*1000),'max_protrusion_after_mm':float((target-hx).max()*1000),'max_vertex_move_mm':float(np.linalg.norm(nv-ev,axis=1).max()*1000)}
setcolor('head_skin',hcnew)
# Exact positions/morph accessors of every facial mesh except ear positions remain untouched.
# Hair scalp foundation is retained; make exposed base matte and close tiny crown peak.
cap=position('hair_scalp_cap');cap[:,1]+=.0014*smooth((cap[:,1]-.260)/.013);setpos('hair_scalp_cap',cap)
p=prim('hair_scalp_cap');mat=prim('hair_crown_sweep')['material'];g['materials'][mat]['pbrMetallicRoughness']['roughnessFactor']=.65
import copy
capmat=copy.deepcopy(g['materials'][mat]);capmat['name']='P131 matte scalp foundation';capmat['pbrMetallicRoughness']['roughnessFactor']=.96;g['materials'].append(capmat);p['material']=len(g['materials'])-1
# Use actual head radius, sampled angularly; nape and sideburn locations are anchored to reference ear landmarks.
center=-.009;d=head[:,[0,2]]-[0,center];theta=np.arctan2(d[:,0],d[:,1]);rr=np.linalg.norm(d,axis=1)
kdt=KDTree(len(head)*3);meta=[]
for shift in (-2*pi,0,2*pi):
 for a,y,r in zip(theta,head[:,1],rr):
  i=len(meta);meta.append(float(r));kdt.insert(((a+shift)*.065,float(y),0),i)
kdt.balance()
def surface(a,y,offset):
 a=(a+pi)%(2*pi)-pi;y=float(np.clip(y,.085,.2725))
 near=kdt.find_n((a*.065,y,0),6);w=np.array([1/max(q[2],.00015) for q in near]);r=np.dot(w,[meta[q[1]] for q in near])/w.sum()+offset
 return np.array([r*sin(a),y,center+r*cos(a)])
# Use Blender curve evaluation rather than a painted projection onto a closed helmet.
bpy.ops.wm.read_factory_settings(use_empty=True)
profile=bpy.data.curves.new('P131 oval strand','CURVE');profile.dimensions='2D';sp=profile.splines.new('POLY');sp.points.add(11)
for i,p in enumerate(sp.points):
 a=i*2*pi/12;p.co=(.00255*cos(a),.00105*sin(a),0,1)
sp.use_cyclic_u=True;prof=bpy.data.objects.new('P131 profile',profile);bpy.context.collection.objects.link(prof)
rng=np.random.default_rng(131);groups={};t=np.linspace(0,1,40)
def guide(name,a0,y0,a1,y1,width,lift,arch=.002,tip=.025,curve=.04):
 aa=a0+(a1-a0)*(t+curve*sin(pi*t));yy=y0+(y1-y0)*t+arch*sin(pi*t)
 points=np.array([surface(float(a),float(y),float(.0013+lift*sin(pi*u)**.75+.0007*(1-u))) for a,y,u in zip(aa,yy,t)])
 groups.setdefault(name,[]).append((points,width,tip))
# Reference sideburn is an irregular tapered wedge immediately anterior to the ear.
# Ear front z=-.003, lower edge y=.106; anchors maintain clearance from ear and eyes.
for sign,suffix in [(-1,'L'),(1,'R')]:
 for j in range(18):
  u=j/17;a0=sign*(1.02+.27*u);a1=sign*(1.22+.12*u)
  y0=.189+.016*(1-u);y1=.112+.030*u+rng.uniform(-.004,.004)
  guide('hair_sideburn_'+suffix,a0,y0,a1,y1,rng.uniform(.66,1.25),.0021,arch=.002,tip=.015)
 # Nape starts behind the ear, flows diagonally toward the tie and tapers into neck.
 for j in range(27):
  u=j/26;a0=sign*(1.80+.70*u);a1=sign*(2.08+.91*u)
  y0=.164+.027*u;y1=.103+.026*u+rng.uniform(-.004,.004)
  guide('hair_nape_detail_'+suffix,a0,y0,a1,y1,rng.uniform(.65,1.23),.003,arch=.005,tip=.025)
 # Fill exposed rear central strip, with alternating curved flow and irregular starts.
 for j in range(35):
  u=j/34;a0=sign*(2.27+.86*u);a1=sign*(2.79+.33*u)
  y0=.250+.019*u-rng.uniform(0,.010);y1=.137+.012*(1-u)
  guide('hair_back_fill',a0,y0,a1,y1,rng.uniform(.85,1.65),.0035,arch=.003,tip=.15)
 # Close exposed crown gap with a thin, irregular overlay following part-to-back direction.
 for j in range(22):
  u=j/21;a0=sign*(.12+.62*u);a1=sign*(1.30+1.78*u)
  y0=.2685+rng.uniform(-.003,.003);y1=.227-.022*u
  guide('hair_crown_fill',a0,y0,a1,y1,rng.uniform(.75,1.3),.0035,arch=.001,tip=.10)
def srgb(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
counts={};hair_new={}
for name,locks in groups.items():
 vs=[];fs=[];cs=[];base=0
 for coords,width,tip in locks:
  cv=bpy.data.curves.new(name+'_guide','CURVE');cv.dimensions='3D';cv.bevel_mode='OBJECT';cv.bevel_object=prof;cv.use_fill_caps=True
  s=cv.splines.new('POLY');s.points.add(len(coords)-1)
  for j,(p,c) in enumerate(zip(s.points,coords)):
   u=j/(len(coords)-1);p.co=(*map(float,c),1);p.radius=float(width*(tip+(1-tip)*(1-u**2.0))*(.75+.25*sin(pi*u)))
  ob=bpy.data.objects.new(name+'_guide',cv);bpy.context.collection.objects.link(ob)
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
  v=np.array([p.co[:] for p in me.vertices]);f=np.array([p.vertices[:] for p in me.loop_triangles],dtype='u4')
  assert len(v) and len(f) and np.isfinite(v).all()
  rgb=np.clip(np.array([.23,.205,.19])+rng.uniform(-.032,.032),.07,.35)
  vs.append(v);fs.append(f+base);cs.append(np.tile(srgb(rgb),(len(v),1)));base+=len(v)
  ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(cv)
 v=np.concatenate(vs);f=np.concatenate(fs);c=np.concatenate(cs)
 p={'attributes':{'POSITION':append(v,limits=True),'NORMAL':append(normals(v,f)),'COLOR_0':append(c)},'indices':append(f.ravel(),'SCALAR',True),'material':mat,'mode':4}
 g['meshes'].append({'name':name,'primitives':[p]});i=len(g['nodes']);g['nodes'].append({'name':name,'mesh':len(g['meshes'])-1});root['children'].append(i);counts[name]=len(locks)
 hair_new[name]={'vertices':len(v),'triangles':len(f),'min_mm':(v.min(0)*1000).tolist(),'max_mm':(v.max(0)*1000).tolist()}
assert bytes(b[:len(initial)])==initial
g['asset']['generator']='P131 Blender local ear and hair regression'
g['buffers'][0]['byteLength']=len(b);j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);bb=b+b'\0'*(-len(b)%4)
dst=out/'Shion_P131_REVIEW.glb';dst.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bb),b'BIN\0')+bb)
report={'source_sha256':expected,'output_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'bytes':dst.stat().st_size,'ear_regression':ear_report,'hair_guides':counts,'hair_parts':hair_new,'animations':len(g['animations']),'meshes':len(g['meshes']),'releaseApproved':False,'limitations':'Manual reference landmark guidance; medial vertex exposure is relative to fitted head, not a rendered visibility proof. Crown/back fill and sideburn/nape not visually approved.'}
(out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
