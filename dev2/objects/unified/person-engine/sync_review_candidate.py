"""Install a validated new revision of an existing UNAPPROVED person candidate only."""
import argparse, hashlib, json, re, shutil, struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('artifact',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[2];req=json.loads(a.request.read_text());ident=req['assetId']
assert re.fullmatch(r'[A-Z][A-Z0-9_]{0,79}',ident)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
registry_file=root/'registry.json';reg=json.loads(registry_file.read_text());rows=[r for r in reg['items'] if r['id']==ident];assert len(rows)==1
row=rows[0]
assert row['domain']=='person' and row['status']=='candidate' and row.get('approved') is not True and row.get('active') is not False and row.get('activeRevision') is None, 'approved/deleted person cannot be modified'
assert row['candidateModel']=='generated/'+ident+'/candidate.glb' and row['candidateMetadata']=='generated/'+ident+'/candidate.json' and row['partDefinition']=='generated/'+ident+'/parts.json'
target=root/'generated'/ident;source=a.artifact/'generated'/ident
assert source.is_dir() and not source.is_symlink()
meta=json.loads((source/'candidate.json').read_text());parts=json.loads((source/'parts.json').read_text())
assert meta['assetId']==ident and parts['assetId']==ident and meta['reference']['assetId']==row['referenceAssetId']
assert meta['approvalRequired'] and not meta['publicationAllowed'] and not meta['registrationReady'] and meta['status']=='review_required'
assert sha(source/'candidate.glb')==meta['glbSha256']==req['candidateSha']
raw=(source/'candidate.glb').read_bytes();assert struct.unpack('<4sII',raw[:12])==(b'glTF',2,len(raw))
length,kind=struct.unpack('<I4s',raw[12:20]);assert kind==b'JSON'
g=json.loads(raw[20:20+length]);clips=[x['name'] for x in g['animations']]
master=json.loads((root/'action-master.json').read_text());bindings={x['id']:x['clipBinding'] for x in master['actions'] if x.get('clipBinding')}
assert set(clips)==set(meta['animations']) and set(clips)<=set(bindings.values()) and len(g['skins'])>=1
for action in ('idleAction','walkAction'):assert bindings[master['policy']['locomotion'][action]] in clips
if row['candidateRevision']==req['candidateSha']:
    assert sha(target/'candidate.glb')==req['candidateSha'];print('candidate already synchronized');raise SystemExit(0)
assert row['candidateRevision']==req['expectedPreviousSha']==sha(target/'candidate.glb'), 'existing candidate changed'
names=['candidate.glb','candidate.json','parts.json','validation/front.png','validation/back.png','validation/side.png','validation/posed-validation.json']
for name in names:
    file=source/name;assert file.is_file() and not file.is_symlink(), name
    if name.endswith('.png'):assert file.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
    if name.endswith('.json'):json.loads(file.read_text())
for name in names:
    (target/name).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,target/name)
row['candidateRevision']=req['candidateSha'];row['registrationReady']=False;row['behaviorVerification']='review_required'
registry_file.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
transfer=root/'asset-transfer.json';table=json.loads(transfer.read_text());updated=False
for entry in table['files']:
    if entry.get('assetId')==ident and entry.get('path') in ['generated/'+ident+'/'+n for n in names]:
        f=root/entry['path'];entry['sha256']=sha(f);entry['sizeBytes']=f.stat().st_size;updated=True
if updated:transfer.write_text(json.dumps(table,ensure_ascii=False,indent=2)+'\n')
print('Synchronized unapproved',ident,'clips',len(clips),'sha',req['candidateSha'])
