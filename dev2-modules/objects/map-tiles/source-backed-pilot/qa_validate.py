"""Independent GLB/PNG manifest integrity checks. No visual approval."""
import argparse, hashlib, json, struct, io
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
limits={'near':12000,'mid':4000,'far':1500};sizes={'near':1024,'mid':512,'far':256}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
reports=[]
for f in sorted(a.root.rglob('manifest.json')):
 m=json.loads(f.read_text());assert not any(m[k] for k in ('approved','placementAllowed','publicationAllowed'))
 assert m['revision'] in range(1,6) and m['revisionLimit']==5
 assert m['candidateId']==f.parent.parent.name and f.parent.name==f"revision-{m['revision']}"
 assert len(m['lods'])==3 and {r['lod'] for r in m['lods']}==set(limits)
 for r in m['lods']:
  lod=r['lod'];glb=f.parent/(lod+'.glb');raw=glb.read_bytes()
  assert sha(glb)==r['sha256'] and len(raw)==r['bytes']
  magic,ver,total=struct.unpack_from('<4sII',raw);assert (magic,ver,total)==(b'glTF',2,len(raw))
  n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);binary=raw[28+n:]
  tris=[sum(j['accessors'][q['indices']]['count']//3 for q in mesh['primitives']) for mesh in j['meshes']]
  assert sum(tris[z['mesh']] for z in j['nodes'] if 'mesh' in z)==r['triangles']<=limits[lod]
  ds=[]
  for img in j['images']:
   v=j['bufferViews'][img['bufferView']];o=v.get('byteOffset',0)
   with Image.open(io.BytesIO(binary[o:o+v['byteLength']])) as im:
    assert max(im.size)<=sizes[lod],(f,lod,im.size)
    ds.append(im.size);im.verify()
  assert ds and len(ds)==r['images']
  assert len(r['renders'])==(2 if lod=='near' else 1)
  for rr in r['renders']:
   fp=f.parent/rr['file'];assert sha(fp)==rr['sha256']
   with Image.open(fp) as im:im.verify()
  reports.append({'candidate':m['candidateId'],'revision':m['revision'],'lod':lod,'triangles':r['triangles'],'bytes':r['bytes'],'textureDimensions':ds})
assert reports
print(json.dumps({'glbCount':len(reports),'candidateCount':len({r['candidate'] for r in reports}),'integrityPassed':True,'visualApproval':False,'devicePerformanceVerified':False,'records':reports},indent=2))
