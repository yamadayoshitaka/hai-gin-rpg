from pathlib import Path
import sys,struct,json,numpy as np
from render import load
a,b=map(Path,sys.argv[1:]);x,y=load(a),load(b)
assert len(x)==len(y)==51
for k in x:
 for u,v in zip(x[k][:3],y[k][:3]):assert np.array_equal(u,v),k
 for t in x[k][3]:assert np.array_equal(x[k][3][t],y[k][3][t]),(k,t)
def meta(p):
 r=p.read_bytes();return json.loads(r[20:20+struct.unpack_from('<I',r,12)[0]])
assert meta(a)['animations']==meta(b)['animations'] and len(meta(b)['animations'])==15
print('PASS geometry, color, morphs, 15 animation definitions preserved')
