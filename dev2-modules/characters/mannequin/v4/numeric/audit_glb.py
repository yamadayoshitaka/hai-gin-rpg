"""Internal GLB structural preflight; not official Khronos validator."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
sizes={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4};width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16,'MAT3':9,'MAT2':4}
def audit(path):
 d,b=glb(path);err=[];checks={};views=d['bufferViews'];accessors=d['accessors'];tri=0;verts=0;maxskin=0.;morphs=0
 for i,v in enumerate(views):
  if v.get('byteOffset',0)+v['byteLength']>len(b):err.append(['buffer_view_outside_bin',i])
 for i,a in enumerate(accessors):
  s=sizes[a['componentType']];w=width[a['type']];n=a['count']
  if n<=0:err.append(['nonpositive_accessor_count',i])
  if 'bufferView' in a:
   v=views[a['bufferView']];o=a.get('byteOffset',0);stride=v.get('byteStride',w*s)
   if (o+v.get('byteOffset',0))%s or o+(n-1)*stride+s*w>v['byteLength']:err.append(['accessor_stride_or_bounds',i])
  if 'sparse' in a:
   sp=a['sparse'];co=sp['count'];ii=sp['indices'];vv=sp['values'];bs=sizes[ii['componentType']];iv=views[ii['bufferView']];av=views[vv['bufferView']]
   if co>n or ii.get('byteOffset',0)+co*bs>iv['byteLength'] or vv.get('byteOffset',0)+co*s*w>av['byteLength']:err.append(['sparse_out_of_range',i]);continue
   ids=np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4'}[ii['componentType']],count=co,offset=iv.get('byteOffset',0)+ii.get('byteOffset',0))
   if (ids>=n).any() or (np.diff(ids.astype(np.int64))<=0).any():err.append(['sparse_index_order_or_bounds',i])
  try:q=read(d,b,i)
  except Exception as ex:err.append(['read_failed',i,str(ex)]);continue
  if not np.isfinite(q).all():err.append(['nonfinite',i])
  if not a.get('normalized',False) and 'min' in a and not np.allclose(q.min(0),a['min'],rtol=1e-5,atol=1e-7):err.append(['min_mismatch',i])
  if not a.get('normalized',False) and 'max' in a and not np.allclose(q.max(0),a['max'],rtol=1e-5,atol=1e-7):err.append(['max_mismatch',i])
 for m in d['meshes']:
  for p in m['primitives']:
   attrs=p['attributes'];a=accessors[attrs['POSITION']];n=a['count'];verts+=n
   for k,i in attrs.items():
    if accessors[i]['count']!=n:err.append(['attribute_count',m['name'],k])
   if 'indices' in p:
    ix=read(d,b,p['indices']);tri+=len(ix)//3
    if ix.max()>=n or len(ix)%3:err.append(['indices_invalid',m['name']])
   for target in p.get('targets',[]):
    morphs+=1
    for k,i in target.items():
     if accessors[i]['count']!=n:err.append(['target_count',m['name'],k])
   if 'JOINTS_0' in attrs:
    j=read(d,b,attrs['JOINTS_0']);wt=read(d,b,attrs['WEIGHTS_0']);maxskin=max(maxskin,float(np.abs(wt.sum(1)-1).max()))
    if j.max()>=len(d['skins'][0]['joints']) or (wt<0).any():err.append(['skin_invalid',m['name']])
 return {'file':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'accessors':len(accessors),'meshes':len(d['meshes']),'vertices':verts,'triangles':tri,'morph_target_mesh_slots':morphs,'bones':len(d['skins'][0]['joints']),'skin_weight_max_error':maxskin,'errors':err,'approved':False}
if __name__=="__main__":
    args=sys.argv[1:];report=Path('work/glb_structural_report.json')
    if '--report' in args:
     i=args.index('--report');report=Path(args[i+1]);del args[i:i+2]
    r=[audit(x) for x in args];report.write_text(json.dumps(r,indent=2));print([(x['file'],x['accessors'],x['triangles'],len(x['errors']),x['errors'][:5]) for x in r],flush=True)
    
    if any(x["errors"] for x in r):raise SystemExit(1)
