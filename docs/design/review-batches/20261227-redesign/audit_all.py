"""Read-only audit: 30 real GLBs, 10 independent review attempts."""
from pathlib import Path
import json,hashlib,struct,io,ast
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
node=next(n for n in ast.parse((root.parent/'batch'/'dev2_universal_quality.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='glb_structure')
env={'Path':Path,'json':json,'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'<official-glb-structure>','exec'),env)
decisions={
'ice':{1:'REJECTED: artificial water-like caustic repetition and straight fractures',2:'REJECTED: indistinct matte white slab and dashed fractures',3:'REJECTED: camouflage-like abrupt snow patches and repeating pattern',4:'REJECTED: muted blurry surface, insufficient microstructure and convincing solid ice',5:'FINAL_REJECTED_HOLD: detailed photographed snow/frost but still reads like matte frosted snow/concrete; procedural Ice002-derived core and repeated texture, insufficient photoreal solid ice; no new attempt'},
'vegetation':{1:'REJECTED: detached twigs and hollow crown',2:'REJECTED: persistent hollow V-shaped canopy and sparse central foliage',3:'ISOLATED_VISUAL_PASS: denser asymmetric autumn oak crown, actual photo leaf surfaces, connected branches; project-threshold silhouette and 3D occupied-cell checks pass. Runtime/map device approval pending'},
'guardrail':{1:'REWORK: good isolated geometry/material but oversized textures and unverified modular endpoint join',2:'ISOLATED_VISUAL_PASS: wood grain, stone contact and metal hardware credible in 4 views plus paired section; all far maps 256px; runtime/provenance/map device gates pending'}}
report={'oldIdsFrozen':True,'authorization':'New distinct design and new IDs only, maximum 5 attempts explicitly permitted. Not a reset of previous attempts.','oldHistoryDiscrepancy':'Old ice and shrub ledger 2/5 contradicts prior chat ice 4/5 then final, shrub already 5/5; previous additional isolated shrub run may have exceeded cap. Freeze, preserve history. Guardrail old #1/#2 known, later count unclear; freeze.','attempts':[],'formalApproved':0,'placed':0}
for d in sorted(root.glob('attempt*/*/review.json')):
 j=json.loads(d.read_text());p=d.parent;kind=p.name;attempt=j['attempt'];assert kind in decisions and 1<=attempt<=5;assert j['approved']==False and j['placementAllowed']==False
 for lod in j['lod']:
  f=p/lod['file'];b=f.read_bytes();assert sha(f)==lod['sha256'] and len(b)==lod['bytes']
  lod['officialHeaderMetadata']=env['glb_structure'](f)
  n,t=struct.unpack_from('<II',b,12);assert t==0x4e4f534a;g=json.loads(b[20:20+n]);bn,bt=struct.unpack_from('<II',b,20+n);assert bt==0x004e4942 and 28+n+bn==len(b);binary=b[28+n:];assert g['buffers'][0]['byteLength']<=bn
  for v in g['bufferViews']:assert v['buffer']==0 and v.get('byteOffset',0)+v['byteLength']<=bn
  comp={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4};types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
  for ac in g['accessors']:
   v=g['bufferViews'][ac['bufferView']];size=comp[ac['componentType']]*types[ac['type']];st=v.get('byteStride',size);last=ac.get('byteOffset',0)+(ac['count']-1)*st+size;assert last<=v['byteLength'],(f,ac)
  tris=0
  for m in g['meshes']:
   for pr in m['primitives']:
    assert pr.get('mode',4)==4;ac=g['accessors'][pr['indices']];assert ac['count']%3==0;tris+=ac['count']//3
    pos=g['accessors'][pr['attributes']['POSITION']];assert ac.get('max',[0])[0]<pos['count'];assert not any(not np.isfinite(x) for x in [*pos['min'],*pos['max']])
  assert tris==lod['triangles']
  lod['embeddedImageSizes']=[]
  for i in g['images']:
   v=g['bufferViews'][i['bufferView']];off=v.get('byteOffset',0);im=Image.open(io.BytesIO(binary[off:off+v['byteLength']]));lod['embeddedImageSizes'].append(list(im.size));im.verify()
  lod['materialAlphaModes']=[m.get('alphaMode','OPAQUE') for m in g['materials']]
  for r in lod['renders']:
   f0=p/r['file'];assert sha(f0)==r['sha256'];im=Image.open(f0);r['dimensions']=list(im.size);assert im.size in [(768,576),(640,480)];im.verify()
  lod['check']='PASS header, buffer and accessor ranges, triangle totals, embedded images, render hashes'
 j['visualDecision']=decisions[kind][attempt];j['khronosFullValidator']='NOT_RUN';j['devicePerformanceVerified']=False;j['contactSha256']=sha(p/'contact.jpg') if (p/'contact.jpg').is_file() else None
 report['attempts'].append(j)
assert len(report['attempts'])==10
report['counts']={'realGLBs':sum(len(j['lod']) for j in report['attempts']),'renderedReviewImages':sum(len(l['renders']) for j in report['attempts'] for l in j['lod']),'isolatedVisualPass':2,'formalApproved':0,'newIDsRegisteredAsUnapproved':2,'iceAttempts':5,'vegetationAttempts':3,'guardrailAttempts':2}
report['vegetationLOD']={'silhouette':json.loads((root/'attempt3/vegetation-silhouette/silhouette-project-threshold.json').read_text()),'occupancy':json.loads((root/'attempt3/vegetation-silhouette/occupancy.json').read_text())}
(root/'review-audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(report['counts']);print('all audit entries valid')
