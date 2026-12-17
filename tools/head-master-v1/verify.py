"""Validate GLB headers, binary bounds, primitive counts, graph groups and SHA."""
import json,struct,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);d=json.loads((p/'assembly_dimensions.json').read_text());results={}
for f in sorted(p.rglob('*.glb')):
    b=f.read_bytes();magic,version,size=struct.unpack_from('<4sII',b)
    if magic!=b'glTF' or version!=2 or size!=len(b):raise ValueError(f)
    n,typ=struct.unpack_from('<I4s',b,12)
    if typ!=b'JSON':raise ValueError('missing JSON')
    x=json.loads(b[20:20+n]); views=x.get('bufferViews',[]); acc=x.get('accessors',[])
    for view in views:
        if view.get('byteOffset',0)+view['byteLength']>x['buffers'][view['buffer']]['byteLength']:raise ValueError('bad buffer')
    tri=sum(acc[q['indices']]['count']//3 for m in x.get('meshes',[]) for q in m['primitives'] if q.get('mode',4)==4)
    name=str(f.relative_to(p));results[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'triangles':tri,'meshes':len(x.get('meshes',[]))}
for k,v in d['groups'].items():
    if results[v['file']]['sha256']!=v['sha256']:raise ValueError(k)
if results['reina_head_master.glb']['triangles']!=d['roundtrip_triangles']:raise ValueError('triangle mismatch')
if sum(results[v['file']]['triangles'] for v in d['groups'].values())!=d['triangles']:raise ValueError('part triangles mismatch')
(p/'glb_verify.json').write_text(json.dumps({'files':results,'all_passed':True,'scope':'container/header/buffer lengths, group file hashes, total triangles; not artistic quality'},indent=2))
print(len(results),'GLB verified')
