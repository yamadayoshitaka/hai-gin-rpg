"""GLB inventory: reusable semantic taxonomy plus exact mesh/node/joint bindings, no fabricated separability."""
import json,sys,hashlib,struct,re
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
raw=p.read_bytes();assert raw[:4]==b'glTF' and struct.unpack('<I',raw[8:12])[0]==len(raw)
g=json.loads(raw[20:20+struct.unpack('<I',raw[12:16])[0]])
nodes=g['nodes'];meshes=g['meshes'];mat=g.get('materials',[]);skins=g.get('skins',[])
groups=[
 ('head','頭部',['head','skull','face']),('eyes','眼球・眼瞼',['eye','eyelid','iris','lash','brow']),('nose','鼻',['nose']),('mouth','口腔・唇・歯',['mouth','lip','teeth','tongue']),('ears','耳',['ear']),('hair','髪',['hair','bang','braid']),('neck','首',['neck']),('torso','胴体・身体',['body','torso','chest','waist','pelvis']),('arms','腕・手・指',['arm','hand','finger','elbow','wrist']),('legs','脚・足・指',['leg','foot','toe','knee','ankle','thigh','calf']),
 ('clothing','衣装',['cloth','outfit','shirt','coat','skirt','pants','cape','dress','ranger','tunic','peasant','jacket','trouser']),('armor','防具・装備',['armor','armour','boot','glove','gauntlet','plate','belt','pauldron','helmet','shoulderpad']),('weapon','武器',['sword','weapon','sheath','scabbard','blade','bow','dagger']),('accessory','装飾',['accessor','earring','jewel','necklace','brooch','strap']),('unresolved','未分類・確認待ち',[])]
def classify(name):
 s=name.lower();return next((id for id,label,keys in groups if any(k in s for k in keys)),'unresolved')
mesh_bindings=[]
for i,n in enumerate(nodes):
 if 'mesh' not in n:continue
 m=meshes[n['mesh']];materials=sorted({mat[x['material']].get('name','') for x in m['primitives'] if 'material'in x})
 name=n.get('name','');mname=m.get('name','');label=classify(' '.join([name,mname,*materials]))
 mesh_bindings.append(dict(partId=f'PART_{i:04d}',nodeIndex=i,nodeName=name,meshIndex=n['mesh'],meshName=mname,groupId=label,materials=materials,skinIndex=n.get('skin'),primitiveCount=len(m['primitives']),vertexCount=sum(g['accessors'][x['attributes']['POSITION']]['count'] for x in m['primitives']),separable=True,reviewRequired=True))
joints=sorted(set(j for skin in skins for j in skin['joints']));parents={child:i for i,n in enumerate(nodes) for child in n.get('children',[])}
bone=[dict(jointId=f'BONE_{i:04d}',nodeIndex=i,name=nodes[i].get('name',''),parentNodeIndex=parents.get(i),groupId=classify(nodes[i].get('name',''))) for i in joints]
animations=[]
for a in g.get('animations',[]):
 channels=a['channels'];targets=sorted({c['target']['node'] for c in channels if 'node'in c['target']})
 animations.append(dict(id=a.get('name',''),targetNodes=targets,targetJointCount=len(set(targets)&set(joints)),channelCount=len(channels),durationSec=max((g['accessors'][s['input']].get('max',[0])[0] for s in a['samplers']),default=0)))
required={'combat_idle','combat_walk','slash_down','slash_diag','thrust','sword_guard','parry','arena_evade','hit_react','down','recover','draw_sword','sheathe_sword','jump_slash'}
assert len(mesh_bindings)>0 and len(joints)>20 and required <= {a['id'] for a in animations}, (len(joints),[a['id'] for a in animations])
assert any(x['skinIndex'] is not None for x in mesh_bindings)
assert all(a['targetJointCount']>0 for a in animations if a['id'] in required)
# A mesh can span several body regions. Semantic completeness is not inferred from a name.
taxonomy=[dict(id=id,name=label,meshPartIds=[p['partId'] for p in mesh_bindings if p['groupId']==id],boneIds=[b['jointId'] for b in bone if b['groupId']==id],status='review_required' if any(x['groupId']==id for x in mesh_bindings) else 'not_separately_bound') for id,label,_ in groups]
doc=dict(schemaVersion=1,assetId='PERSON_COMBAT_BASELINE_001',sourceSha256=hashlib.sha256(raw).hexdigest(),taxonomy=taxonomy,meshParts=mesh_bindings,bones=bone,animations=animations,reviewRequired=True,partDefinitionPolicy='semantic group is reusable across characters; exact mesh and bone bindings are per GLB. Missing separable groups stay unbound, never fabricated.')
(out/'parts.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
meta=dict(assetId=doc['assetId'],domain='person',status='review_required',approvalRequired=True,registrationReady=False,publicationAllowed=False,sourceMode='existing_project_combat_asset_readonly_copy',glbSha256=doc['sourceSha256'],meshCount=len(meshes),skinCount=len(skins),jointCount=len(joints),animations=[a['id'] for a in animations],partsManifest='parts.json',sourceReference='old DEV commander-female r53 test master; NOT a reconstruction of PERSON_REF_001',inferredFields=['semantic classification based on node/material names requires review'])
(out/'candidate.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('ACTUAL GLB',len(mesh_bindings),'mesh nodes',len(joints),'joints',len(animations),'animations',[(t['id'],len(t['meshPartIds'])) for t in taxonomy])
