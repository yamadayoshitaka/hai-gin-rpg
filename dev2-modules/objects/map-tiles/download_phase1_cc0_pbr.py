#!/usr/bin/env python3
"""Download and verify CC0 Poly Haven PBR maps for isolated phase-one source trials.
No registry, approval, or placement mutations. No implicit license approval.
"""
import argparse,hashlib,json,urllib.request,urllib.parse,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--lane',required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--max-assets',type=int,default=1)
a=p.parse_args()
root=Path(__file__).resolve().parent
tasks=[x for x in json.loads((root/'phase1-glb-production-backlog.json').read_text())['tasks'] if x['lane']==a.lane]
assert tasks and a.max_assets in (1,2)
def request(url,binary=False):
    req=urllib.request.Request(url,headers={'User-Agent':'SILVER-REIGN-DEV2/1.0 (source verification)'})
    for n in range(3):
        try:
            with urllib.request.urlopen(req,timeout=55) as f:
                assert f.status==200
                return f.read()
        except Exception:
            if n==2:raise
            time.sleep(2*(n+1))
def fetch_json(url):return json.loads(request(url))
catalog=fetch_json('https://api.polyhaven.com/assets?t=textures')
lane_terms={'terrain':['gravel','ground','sand'],'relief':['rock','cliff','stone'],'vegetation':['forest','grass','moss'],'water':['wet','water','rock'],'road':['road','paving','cobble'],'transition':['ground','soil','rock'],'detail':['stone','gravel','rock']}
terms=lane_terms[a.lane]
ranked=[]
for aid,meta in catalog.items():
    name=(aid+' '+str(meta.get('name',''))).lower()
    score=sum(3 if term in aid.lower() else 1 for term in terms if term in name)
    if score:ranked.append((-score,aid))
ranked.sort()
results=[]
for _,aid in ranked[:a.max_assets]:
    files=fetch_json('https://api.polyhaven.com/files/'+urllib.parse.quote(aid))
    maps={}
    for kind in ('Diffuse','Normal','Rough'):
        options=files.get(kind,{})
        resolution=next((k for k in ('1k','2k','4k') if k in options),None)
        if not resolution:continue
        variants=options[resolution]
        entry=next((v for k,v in variants.items() if k.lower() in ('jpg','jpeg','png') and isinstance(v,dict) and v.get('url')),None)
        if not entry:continue
        url=entry['url']
        if urllib.parse.urlparse(url).scheme!='https':continue
        if not urllib.parse.urlparse(url).hostname.endswith(('polyhaven.com','polyhaven.org','polyhaven.net','polyhavenusercontent.com')):
            # Poly Haven may serve files from external CDNs; require manual domain review.
            continue
        raw=request(url,True)
        assert len(raw)>1000
        digest=hashlib.sha256(raw).hexdigest()
        if entry.get('sha256') and digest.lower()!=entry['sha256'].lower():raise ValueError('hash mismatch '+aid+' '+kind)
        suffix='.png' if raw[:8]==b'\x89PNG\r\n\x1a\n' else '.jpg' if raw[:3]==b'\xff\xd8\xff' else None
        if not suffix:raise ValueError('unexpected image header')
        target=a.output/aid/(kind.lower()+suffix)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
        maps[kind]={'path':str(target.relative_to(a.output)),'sha256':digest,'bytes':len(raw),'sourceUrl':url}
    results.append({'assetId':aid,'sourcePage':'https://polyhaven.com/a/'+aid,'licensePolicy':'https://polyhaven.com/license','sourceFileDownloaded':bool(maps),'maps':maps,'licenseVerifiedForSpecificFile':False,'photorealApproved':False,'approved':False,'placementAllowed':False})
a.output.mkdir(parents=True,exist_ok=True)
(a.output/'manifest.json').write_text(json.dumps({'lane':a.lane,'phase':'source_trial_only','results':results,'approved':False,'placementAllowed':False},indent=2)+'\n')
print('SOURCE_TRIAL',a.lane,len(results),sum(len(x['maps']) for x in results))
