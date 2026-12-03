"""Blender custom split-normal finishing at the lower hair root transition.
Keep original glTF topology, animation and skin data. Do not replace material by unlit."""
import bpy,sys,json,struct,hashlib
from pathlib import Path
from mathutils.kdtree import KDTree
import numpy as np
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:]);meshes={m['name']:m['primitives'][0] for m in g['meshes']}
types={'SCALAR':1,'VEC3':3};dtypes={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
def read(i):
 a=g['accessors'][i];bv=g['bufferViews'][a['bufferView']];dt=np.dtype(dtypes[a['componentType']]);k=types[a['type']]
 return np.ndarray((a['count'],k),dtype=dt,buffer=buf,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
def kd(p):
 t=KDTree(len(p))
 for i,q in enumerate(p):t.insert(q,i)
 t.balance();return t
p=meshes['hair_fused'];v=read(p['attributes']['POSITION']);f=read(p['indices']).reshape(-1,3);old=read(p['attributes']['NORMAL']);h=read(meshes['head_neck']['attributes']['POSITION'])
# Build actual Blender mesh; calculate geometric vertex normals.
m=bpy.data.meshes.new('P170_root_finish');m.from_pydata(v.tolist(),[],f.tolist());m.update()
geom=np.array([tuple(q.normal) for q in m.vertices],dtype=np.float32);geom=unit(geom)
ht=kd(h);dist=np.array([ht.find(q)[2] for q in v]);rad=unit(v-np.array([0,.12,-.02]));outer=(geom[:,1]>-.1)&((geom*rad).sum(1)>.45)
# Restrict to visible-side root zone, leave crown/back untouched.
seed=(geom[:,1]<-.45)&(v[:,1]>.095)&(dist>.001)&(v[:,2]>-.035)&(v[:,1]<.185)
assert seed.any() and outer.any()
st=kd(v[seed]);near=np.array([st.find(q)[2] for q in v]);w=np.exp(-(near/.003)**2)*np.clip((-geom[:,1]+.05)/.7,0,1)*np.clip((v[:,1]-.085)/.025,0,1)
ot=kd(v[outer]);og=geom[outer];sel=w>.005;target=geom.copy()
for i in np.flatnonzero(sel):
 nn=ot.find_n(v[i],8);ix=np.array([x[1] for x in nn]);ds=np.array([x[2] for x in nn]);target[i]=(og[ix]*np.exp(-(ds/.01)**2)[:,None]).sum(0)
target=unit(target);dot=np.clip((geom*target).sum(1),-1,1);tangent=unit(target-geom*dot[:,None]);theta=np.minimum(np.arccos(dot),np.deg2rad(65))*w
q=unit(geom*np.cos(theta)[:,None]+tangent*np.sin(theta)[:,None]);new=old.copy();new[sel]=q[sel]
# Assign groom custom normals using Blender's actual mesh API. Export the custom
# vertex vectors into the original GLB to avoid reindexing the facial animation.
for face in m.polygons:face.use_smooth=True
m.use_auto_smooth=True
m.normals_split_custom_set_from_vertices(new.tolist());m.update();m.calc_normals_split()
assert m.has_custom_normals and np.isfinite(new).all()
buf.extend(b'\0'*(-len(buf)%4));off=len(buf);arr=np.ascontiguousarray(new,dtype='<f4');buf.extend(arr.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':arr.nbytes,'target':34962});g['accessors'].append({'bufferView':len(g['bufferViews'])-1,'componentType':5126,'count':len(arr),'type':'VEC3'});p['attributes']['NORMAL']=len(g['accessors'])-1;g['buffers'][0]['byteLength']=len(buf);g['asset']['generator']='P170 Blender root transition custom normals';js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
report={'blender':bpy.app.version_string,'customNormalVertices':int(sel.sum()),'maximumRotationDegrees':float(np.rad2deg(theta).max()),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'releaseApproved':False,'note':'Root shading candidate; geometric contact and actual appearance remain separate checks.'}
out.with_suffix('.groom.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
