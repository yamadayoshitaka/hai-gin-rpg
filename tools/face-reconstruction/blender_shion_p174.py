"""Actual Blender normal finish on new hair strands; preserve original animation and GLB arrays."""
import bpy, sys, struct, json, hashlib
import numpy as np
from pathlib import Path
old,src,dst=map(Path,sys.argv[sys.argv.index('--')+1:])
def load(p):
 r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+n]),bytearray(r[28+n:])
g0,b0=load(old);g,b=load(src)
def arr(g,b,i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC3':3}[a['type']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);return np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize))
oldmeshes={m['name']:m['primitives'][0] for m in g0['meshes']};count=0
for m in g['meshes']:
 if not m['name'].startswith('hair_'):continue
 p=m['primitives'][0];at=p['attributes'];v=arr(g,b,at['POSITION']);f=arr(g,b,p['indices']).reshape(-1,3);n=arr(g,b,at['NORMAL']);k=g0['accessors'][oldmeshes[m['name']]['attributes']['POSITION']]['count']
 if len(v)<=k:continue
 q=v[k:].copy();ff=f[np.all(f>=k,axis=1)].copy()-k
 mesh=bpy.data.meshes.new(m['name']+'_fine_fibres');mesh.from_pydata(q.tolist(),[],ff.tolist());mesh.update();mesh.polygons.foreach_set('use_smooth',np.ones(len(ff),dtype=bool))
 nn=np.empty(len(q)*3,np.float32);mesh.vertices.foreach_get('normal',nn);nn=nn.reshape(-1,3);norm=n[k:].copy();good=np.linalg.norm(nn,axis=1)>.5;norm[good]=norm[good]*.7+nn[good]*.3;mag=np.linalg.norm(norm,axis=1);valid=mag>1e-8;norm[valid]/=mag[valid,None];norm[~valid]=n[k:][~valid];assert np.isfinite(norm).all()
 mesh.use_auto_smooth=True;mesh.normals_split_custom_set_from_vertices(norm.tolist());mesh.update();assert mesh.has_custom_normals
 n[k:]=norm;count+=len(q);bpy.data.meshes.remove(mesh)
assert count>0
g['asset']['generator']='P174 Shion Blender fine fibre normal finish';j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);dst.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
print('Blender',bpy.app.version_string,'normal vertices',count,hashlib.sha256(dst.read_bytes()).hexdigest(),flush=True)
