"""Read-only integrity audit for isolated GLB review outputs."""
import ast, hashlib, io, json, struct
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
script=root/'dev2_universal_quality.py'
# Execute only the unchanged official header/metadata inspection function.
node=next(n for n in ast.parse(script.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='glb_structure')
ns={'Path':Path,'struct':struct,'json':json}
exec(compile(ast.Module(body=[node],type_ignores=[]),str(script),'exec'),ns)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out={}
findings={
'ice':{'verdict':'REJECTED_FINAL_HOLD','reason':'透明な青緑の水面模様が主張し、固い氷・層・曇り・亀裂の立体感が不足。タイル境界の一部は白い光沢と反射で識別できる。','next':'原本再回収と既存履歴照合なしに追加回帰しない。'},
'vegetation':{'verdict':'REJECTED_HOLD','reason':'近景でも葉量が少なく放射状の直線的な枝が目立つ。中遠景は葉がさらに減り、自然な樹冠密度と地面接地が不足。','next':'葉群の空間密度・二次枝・基部を再設計。履歴の残余照合後のみ次回可。'},
'guardrail':{'verdict':'REJECTED_HOLD','reason':'断面・梁・支柱の構造改善は確認。ただし石脚の一部が診断地面外で露出し、木目の反復や金具の材質が不自然。遠景に1024px画像が残り約3MB、実地形・端末未検証。','next':'UV非反復化、地形追従、元JPEGの再符号化による全テクスチャLODを修正。履歴照合後のみ次回可。'}}
for kind,details in findings.items():
 d=root/'output'/kind; review=json.loads((d/'review.json').read_text())
 for lod in review['lod']:
  p=d/lod['file'];assert p.stat().st_size==lod['bytes'] and sha(p)==lod['sha256']
  lod['officialHeaderMetadataCheck']=ns['glb_structure'](p)
  b=p.read_bytes();n,t=struct.unpack_from('<II',b,12);assert t==0x4e4f534a
  j=json.loads(b[20:20+n]); bn,bt=struct.unpack_from('<II',b,20+n);assert bt==0x004e4942 and 28+n+bn==len(b)
  binary=b[28+n:];assert len(j['buffers'])==1 and j['buffers'][0]['byteLength']<=bn
  for v in j['bufferViews']:
   assert v['buffer']==0 and v.get('byteOffset',0)+v['byteLength']<=bn
  tris=0
  for mesh in j['meshes']:
   for p0 in mesh['primitives']:
    assert p0.get('mode',4)==4
    tri=j['accessors'][p0['indices']]['count'];assert tri%3==0;tris+=tri//3
    assert all(i<len(j['accessors']) for i in p0['attributes'].values())
  assert tris==lod['triangles']
  sizes=[]
  for im in j['images']:
   v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0)
   img=Image.open(io.BytesIO(binary[off:off+v['byteLength']]));sizes.append(list(img.size));img.verify()
  lod['embeddedImageDimensions']=sizes
  for render in lod['renders']:
   f=d/render['file'];assert sha(f)==render['sha256'];im=Image.open(f);assert im.size==(640,480);im.verify()
  lod['binaryViewBoundsAndImages']='PASS'
 review.update(details);review['manualVisualReviewPerformed']=True
 review['approved']=review['placementAllowed']=review['publicationAllowed']=False
 review['runtimeGate']='NOT_RUN';review['khronosValidator']='NOT_RUN';review['fourSideViews']='INCOMPLETE';review['contactSha256']=sha(d/'contact.jpg')
 out[kind]=review
 summary={'status':'REJECTED_ALL','sourceHead':'ec3e644cdb60de489cae25b8ab68173295eb90ff','originalRuntimeGlbCount':86,'originalNatureGlbCount':57,'approved':0,'placed':0,'regressionPolicy':'One completed render/review per category in this batch. Ice requested final hold; repository queue recorded ice/shrub 2/5. Missing intervening history is not reset or guessed. No further run until ledger reconciled. Guardrail prior count not confirmed. Initial denoise compatibility abort had no completed renders, not a new quality review. Registry and 2D unchanged.','models':out}
(root/'review-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print('all 9 GLB headers, binary view bounds, triangle counts, embedded image decoding, 12 render hashes and dimensions checked')
