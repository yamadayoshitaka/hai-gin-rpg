"""R12 numeric GLB packing and triangle directions (reused from the recovered source)."""
import struct,json
from pathlib import Path
import numpy as np
def pack(doc,b,dst):
 doc['buffers'][0]['byteLength']=len(b)
 j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4);b=bytes(b);b+=b'\0'*(-len(b)%4)
 Path(dst).write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
def directions(t,v):
 a=v[t];cr=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);area=np.linalg.norm(cr,axis=1);return cr,area
