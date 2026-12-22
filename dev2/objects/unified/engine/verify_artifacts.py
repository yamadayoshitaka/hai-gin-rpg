"""Verify active registry graph, physical room objects and new independent anatomical candidate."""
import json,hashlib,struct,re
from pathlib import Path
root=Path(__file__).resolve().parents[2];engine=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def glb(p):
 b=p.read_bytes();assert struct.unpack('<4sII',b[:12])==(b'glTF',2,len(b)),p
 n,t=struct.unpack('<I4s',b[12:20]);assert t==b'JSON';return json.loads(b[20:20+n])
reg=read(root/'registry.json');rows={x['id']:x for x in reg['items']};assert len(rows)==len(reg['items'])
active={id:x for id,x in rows.items() if x.get('viewerEnabled')}
required={'CHAIR_001','TABLE_001','CHANDELIER_002','BENCH_001','KITCHEN_COUNTER_001','HEARTH_001','BED_001','WARDROBE_001','RUG_001','BUILDING_DETAILED_001','MAP_TILE_CANDIDATE_001','PERSON_STRATEGIST_002'}
assert required<=set(active)
assert not {'BUILDING_CANDIDATE_001','PERSON_CANDIDATE_001','PERSON_RIGGED_HULL_001','PERSON_COMBAT_BASELINE_001'}&set(active)
refs={x['assetId']:x for x in read(root/'asset-transfer.json')['files'] if x['role']=='reference-primary'}
for id in required:
 row=rows[id];p=root/row['candidateModel'];g=glb(p);assert g['meshes'],id
 assert row['referenceAssetId'] in refs,id
 ref=refs[row['referenceAssetId']];rp=root/ref['path'];assert rp.is_file() and sha(rp)==ref['sha256'],id
 if 'candidateMetadata'in row:
  m=read(root/row['candidateMetadata']);assert m['glbSha256']==sha(p) and m['approvalRequired'] and not m['publicationAllowed'],id
  assert (p.parent/'preview.jpg').stat().st_size>0,id
 if id in {'BENCH_001','KITCHEN_COUNTER_001','HEARTH_001','BED_001','WARDROBE_001','RUG_001'}:
  assert row['candidateRevision']==sha(p);q=read(root/row['partDefinition']);assert q['assetId']==id and len(q['parts'])>0
  assert g.get('images') and any('normalTexture'in m for m in g['materials']),id
house=root/rows['BUILDING_DETAILED_001']['candidateModel'];b=read(house.parent/'candidate.json');assembly=read(house.parent/'assembly.json');g=glb(house)
instances=assembly['instances'];assert len(instances)==10 and len(set(x['instanceId'] for x in instances))==10
assert {'CHAIR_001','TABLE_001','CHANDELIER_002'} <= {x['objectId'] for x in instances}
for instance in instances:
 id=instance['objectId'];referenced=root/rows[id]['candidateModel'];assert instance['sourceModel']==rows[id]['candidateModel'] and instance['sourceSha256']==sha(referenced),instance
 assert instance['roomId'] in {x['id'] for x in b['building']['rooms']}
 assert any(n.get('extras',{}).get('objectId')==id and n.get('name')==instance['instanceId'] for n in g['nodes']),instance
assert not any(x.startswith(('table','bench','kitchenCounter','hearth','bed','wardrobe','rug','ceilingLight')) for x in assembly['generatedIntrinsicParts'])
assert {'open_door'} <= {a['name'] for a in g['animations']};assert any('normalTexture'in m for m in g['materials'])
maps=read(engine/'room-materials.json')
for id,m in maps.items():
 for key in ('baseColor','normal'):
  f=root/m[key];assert sha(f)==m['sha256'][f.name],id
person=root/rows['PERSON_STRATEGIST_002']['candidateModel'];g=glb(person);parts=read(person.parent/'parts.json');m=read(person.parent/'candidate.json')
assert m['glbSha256']==sha(person) and len(g['skins'][0]['joints'])>=150 and len(parts['parts'])>=50
assert set(x['nodeName'] for x in parts['parts']) <= {x.get('name') for x in g['nodes']}
assert all(x['sourceVertexIds'] for x in parts['faceRegions'].values())
combat=read(root/'unified/person-engine/combat-actions.json');assert {a['clip'] for a in combat['actions']} <= {a['name'] for a in g['animations']}
assert all(any(c['target']['node'] in g['skins'][0]['joints'] for c in a['channels']) for a in g['animations'])
source=root/'unified/person-engine/sources/makehuman';prov=read(source/'PROVENANCE.json');assert prov['license']=='CC0-1.0' and prov['repository']=='https://github.com/makehumancommunity/makehuman'
for f in prov['files']:assert sha(source/f['file'])==f['sha256']
assert not (root/'generated/PERSON_COMBAT_BASELINE_001/candidate.glb').exists()
print('VERIFIED active registry',len(required),'house instances',len(instances),'person parts',len(parts['parts']),'joints',m['jointCount'],'combat clips',len(combat['actions']))
