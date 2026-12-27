"""Read-only runtime height/UV profile from an existing exact regular GLB.
Does not export models or grant approval. Coordinates are glTF world X,Z."""
import hashlib,json,struct,sys
from pathlib import Path
def extract(path,steps=16):
 assert steps in (16,32), 'unsupported runtime grid'
 b=Path(path).read_bytes()
 assert b[:4]==b'glTF'
 n,typ=struct.unpack_from('<II',b,12);assert typ==0x4e4f534a
 d=json.loads(b[20:20+n]);o=20+n+8
 mesh=next(m for m in d['meshes'] if m.get('name')=='PhotogrammetricRelief')
 assert len(mesh['primitives'])==1
 attrs=mesh['primitives'][0]['attributes']
 def accessor(key,width):
  a=d['accessors'][attrs[key]];v=d['bufferViews'][a['bufferView']]
  assert a['componentType']==5126 and not a.get('sparse') and v.get('buffer',0)==0
  off=o+v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',width*4)
  return [struct.unpack_from('<'+'f'*width,b,off+i*stride) for i in range(a['count'])]
 pos=accessor('POSITION',3);uv=accessor('TEXCOORD_0',2);grid={}
 for (x,y,z),(u,v) in zip(pos,uv):
  assert abs(u-(x+2)/2)<1e-4 and abs(v-z/2)<1e-4,'unexpected source UV'
  key=(round(x,4),round(z,4));assert key not in grid or abs(grid[key]-y)<1e-6
  grid[key]=y
 h=[round(grid[(round(-2+4*x/steps,4),round(-2+4*z/steps,4))],6) for z in range(steps+1) for x in range(steps+1)]
 assert all(abs(h[z*(steps+1)+x])<1e-5 for z in range(steps+1) for x in range(steps+1) if x in (0,steps) or z in (0,steps))
 return {'sourceSha256':hashlib.sha256(b).hexdigest(),'steps':steps,'heightSamples':h,'uvRepeatPer4m':2}
if __name__=='__main__':print(json.dumps(extract(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 16)))
