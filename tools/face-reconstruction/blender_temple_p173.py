"""Blender protected normal finish for changed temple vertices."""
import bpy,sys,json,struct,hashlib
from pathlib import Path
import numpy as np
before,src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),bytearray(b[28+n:])
a,ab=read(before);g,b=read(src)
def arr(g,b,i):
 x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];k={'SCALAR':1,'VEC3':3}[x['type']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[x['componentType']]);return np.ndarray((x['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize))
for name in ('hair_fused','hair_swept_fibers'):
 p=next(m['primitives'][0] for m in g['meshes'] if m['name']==name);o=next(m['primitives'][0] for m in a['meshes'] if m['name']==name)
 v=arr(g,b,p['attributes']['POSITION']).copy();f=arr(g,b,p['indices']).reshape(-1,3).copy();old=arr(a,ab,o['attributes']['NORMAL']).copy();new=arr(g,b,p['attributes']['NORMAL']);changed=np.linalg.norm(v-arr(a,ab,o['attributes']['POSITION']),axis=1)>1e-7
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update();mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 nn=np.empty(len(v)*3,dtype=np.float32);mesh.vertices.foreach_get('normal',nn);nn=nn.reshape(-1,3);q=old.copy();q[changed]=old[changed]*.85+nn[changed]*.15;mag=np.linalg.norm(q,axis=1);assert np.all(mag>1e-8);q/=mag[:,None]
 mesh.use_auto_smooth=True;mesh.normals_split_custom_set_from_vertices(q.tolist());mesh.update();assert mesh.has_custom_normals
 new[:]=q
 print(name,'changed',int(changed.sum()),flush=True)
assert g['animations']==a['animations'] and g['skins']==a['skins'];g['asset']['generator']='P173 Blender protected temple normals';js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b);print('P173 Blender',bpy.app.version_string,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
