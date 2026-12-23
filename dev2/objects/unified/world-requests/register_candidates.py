"""Development preview registration, never approval. Reuses the canonical object and asset masters."""
import argparse,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('requests',type=Path);p.add_argument('candidates',type=Path);p.add_argument('--module',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--register-new',action='store_true');a=p.parse_args()
root=a.module;reg=json.loads((root/'registry.json').read_text());rows={r['id']:r for r in reg['items']}
transfers=json.loads((root/'asset-transfer.json').read_text());hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for qpath in sorted(a.requests.glob('*.json')):
    q=json.loads(qpath.read_text());ident=q['assetId'];c=a.candidates/ident;meta=json.loads((c/'candidate.json').read_text());model=c/'candidate.glb'
    assert meta['assetId']==ident and meta['glbSha256']==hashfile(model) and meta['approvalRequired'] and not meta['publicationAllowed']
    if ident in rows:
        r=rows[ident]
        if r.get('active') is False or r.get('status') in ('deleted','retired','disabled'):raise ValueError('retired candidate cannot be restored '+ident)
        print('Existing registration preserved:',ident);continue
    if not a.register_new:raise ValueError('explicit registration required '+ident)
    target=root/'generated'/ident;assert not target.exists()
    target.mkdir(parents=True);shutil.copyfile(model,target/'candidate.glb');shutil.copyfile(c/'candidate.json',target/'candidate.json')
    shutil.copyfile(qpath,target/'request.json')
    # Existing part/ASSY schema, using candidate parts as authoritative.
    structure=dict(objectId=ident,rootAssemblyId=ident+'_ROOT',
       parts=[dict(id=part['id'],materialId=part['materialId'],shape=part['shape']) for part in meta['parts']],
       assemblies=[dict(id=ident+'_ROOT',children=[dict(instanceId='instance_'+part['id'],kind='PART',refId=part['id']) for part in meta['parts']])])
    (target/'structure.json').write_text(json.dumps(structure,ensure_ascii=False,indent=2)+'\n')
    rel='generated/'+ident+'/'
    row=dict(id=ident,name=q['name'],categoryId=q['categoryId'],domain=q['domain'],status='candidate',active=True,approved=False,viewerEnabled=True,registrationReady=False,behaviorVerification='review_required',candidateModel=rel+'candidate.glb',candidateMetadata=rel+'candidate.json',candidateRevision=meta['glbSha256'],activeRevision=None,dimensions=q['dimensions'],placementRole=q['placementRole'],partDefinition=rel+'structure.json',collision=dict(type='mesh',walkable=False),sourceMode='structured_prototype')
    reg['items'].append(row)
    for suffix,role,typ in [('request.json','generation-request','application/json'),('structure.json','registration-structure','application/json'),('candidate.glb','candidate-model','model/gltf-binary'),('candidate.json','candidate-metadata','application/json')]:
        file=target/suffix;fid=ident+'_'+suffix.replace('.','_').upper()
        assert not any(x['id']==fid for x in transfers['files'])
        transfers['files'].append(dict(id=fid,assetId=ident,role=role,path=rel+suffix,sourceName=suffix,mediaType=typ,sizeBytes=file.stat().st_size,sha256=hashfile(file)))
for name,data in [('registry.json',reg),('asset-transfer.json',transfers)]:
    (root/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
