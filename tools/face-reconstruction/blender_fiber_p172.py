"""P172 Blender geometry-derived smooth normals on independent tapered tubes.
Retain the original GLB indices, skin weights, UVs and animation channels."""
import bpy,sys,json,struct,hashlib
from pathlib import Path
import numpy as np
src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:])
p=next(m['primitives'][0] for m in g['meshes'] if m['name']=='hair_swept_fibers')
def read(i):
 a=g['accessors'][i];bv=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);k={'SCALAR':1,'VEC3':3}[a['type']]
 return np.ndarray((a['count'],k),dtype=dt,buffer=buf,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
v=read(p['attributes']['POSITION']);f=read(p['indices']).reshape(-1,3);old=read(p['attributes']['NORMAL'])
report_in=json.loads(src.with_suffix('.audit.json').read_text())
per=report_in['selected']['sides']*(report_in['selected']['surfaceRings']+2)
assert len(v)%per==0 and len(v)//per==report_in['strands']
m=bpy.data.meshes.new('P172 fine silver fiber groom');m.from_pydata(v.tolist(),[],f.tolist());m.update();m.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
nn=np.empty(len(v)*3,dtype=np.float32);m.vertices.foreach_get('normal',nn);nn=nn.reshape(-1,3);good=np.linalg.norm(nn,axis=1)>.5
# Half blend geometry-derived normals with the original area-weighted normals;
# retain a valid unit normal on every vertex including tapered ends.
q=old.copy();q[good]=(nn[good]+old[good])*.5;mag=np.linalg.norm(q,axis=1);ok=mag>1e-8;q[ok]/=mag[ok,None];q[~ok]=[0,1,0]
assert np.isfinite(q).all()
m.use_auto_smooth=True;m.normals_split_custom_set_from_vertices(q.tolist());m.update();assert m.has_custom_normals
buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(np.ascontiguousarray(q,dtype='<f4').tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':q.nbytes,'target':34962});g['accessors'].append({'bufferView':len(g['bufferViews'])-1,'componentType':5126,'count':len(q),'type':'VEC3'});p['attributes']['NORMAL']=len(g['accessors'])-1;g['buffers'][0]['byteLength']=len(buf);g['asset']['generator']='P172 Blender finished tapered fibers';js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
report={'blender':bpy.app.version_string,'strands':len(v)//per,'normalVertices':int(good.sum()),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'releaseApproved':False};out.with_suffix('.blender.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
