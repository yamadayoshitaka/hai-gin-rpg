"""Resolve a CPU candidate job from the canonical object registry, not a fixed character."""
import argparse,hashlib,json,os,re
from pathlib import Path

def resolve(root,asset_id):
    registry=json.loads((root/'registry.json').read_text())
    eligible=[r for r in registry['items'] if r.get('domain')=='person' and r.get('active') is not False and r.get('status') not in ('deleted','disabled','retired')]
    selected=[r for r in eligible if r['id']==asset_id] if asset_id else [r for r in eligible if r.get('mapPreviewDefault') is True]
    if len(selected)!=1:raise ValueError('select exactly one live registered person')
    row=selected[0];asset_id=row['id'];ref=row.get('referenceAssetId')
    if not all(isinstance(s,str) and re.fullmatch(r'[A-Z0-9_]+',s) for s in (asset_id,ref)):raise ValueError('invalid registered person/reference ID')
    folder=root/'references'/ref
    images=sorted(folder.glob('*.png'))
    if not images:raise ValueError('no reference images')
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in images}
    checksum=folder/'SHA256SUMS'
    if checksum.exists():
        verified=set()
        for line in checksum.read_text().splitlines():
            if not line.strip():continue
            digest,name=line.split(maxsplit=1)
            name=name.strip().lstrip('*')
            if hashes.get(name)!=digest:raise ValueError('reference checksum mismatch: '+name)
            verified.add(name)
        if verified!=set(hashes):raise ValueError('reference checksum coverage incomplete')
    names=list(hashes)
    views={v:any(n==v+'.png' or n.endswith('-'+v+'.png') for n in names) for v in ('front','left','right','back','side')}
    if not (views['front'] and views['back'] and (views['side'] or views['left'] or views['right'])):raise ValueError('diagnostic body envelope needs front/back and at least one side')
    complete=all(views[v] for v in ('front','left','right','back'))
    return row,folder,{'assetId':asset_id,'referenceAssetId':ref,'images':hashes,'directions':views,'fourDirectionComplete':complete,'referenceChecksumManifestVerified':checksum.exists(),'reviewRequired':True,'approvalGranted':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--asset-id',default='');ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    root=Path(__file__).resolve().parents[2]
    row,folder,manifest=resolve(root,args.asset_id)
    args.output.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps(manifest,indent=2))
    if os.environ.get('GITHUB_ENV'):
        with open(os.environ['GITHUB_ENV'],'a') as f:
            for k,v in [('DEV2_PERSON_ASSET_ID',row['id']),('DEV2_PERSON_REFERENCE_ID',row['referenceAssetId']),('DEV2_PERSON_REFERENCE_DIR',folder),('DEV2_PERSON_REFERENCE_MANIFEST',args.output),('DEV2_PERSON_OUTPUT_ROOT',args.output.parent/'generated')]:f.write(f'{k}={v}\n')
