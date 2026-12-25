"""Fetch licensed ambientCG CC0 PBR maps; source creation technique is not necessarily photographic."""
import argparse, concurrent.futures, hashlib, io, json, pathlib, time, urllib.error, urllib.request, zipfile
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def fetch(asset,root):
    url=f'https://ambientcg.com/get?file={asset}_1K-JPG.zip'
    folder=root/asset; folder.mkdir(parents=True,exist_ok=True)
    report=folder/'source.json'
    if report.exists():
        data=json.loads(report.read_text())
        if all((folder/v['file']).exists() and digest(folder/v['file'])==v['sha256'] for v in data['images'].values()):return prepare_lods(folder,data)
    req=urllib.request.Request(url,headers={'User-Agent':'SilverReign-DEV2-Nature/1.0'})
    # Do not silently reuse or synthesize photographs. Report the exact upstream
    # host and source identifier so CI failures can be diagnosed and retried.
    print(f'CC0_SOURCE_START asset={asset} url={url}',flush=True)
    content=None
    for attempt in range(4):
        try:
            # Fail fast on inaccessible source hosts instead of waiting for three
            # 90-second TCP connect timeouts for every required photograph.
            with urllib.request.urlopen(req,timeout=35) as res: content=res.read()
            break
        except (TimeoutError,urllib.error.URLError) as exc:
            print(f'{asset} download attempt {attempt+1}/4 failed: {exc}',flush=True)
            if attempt==3:raise RuntimeError(f'{asset}: authentic CC0 PBR source unreachable; no procedural fallback allowed') from exc
            time.sleep(min(3*(attempt+1),9))
    if content is None:raise RuntimeError(f'{asset}: download returned no bytes')
    maps={}
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        for key,suffix,mode in [('color','_Color.jpg','RGB'),('normal','_NormalGL.jpg','RGB'),('roughness','_Roughness.jpg','L'),('height','_Displacement.jpg','L'),('opacity','_Opacity.jpg','L')]:
            match=[x for x in z.namelist() if x.endswith(suffix)]
            if len(match)!=1:
                if key=='opacity':continue
                raise ValueError(f'{asset} missing {key}')
            # Preserve the original CC0 PBR map bytes and source provenance.
            raw=z.read(match[0]); path=folder/(key+'.jpg')
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                if min(im.size)<512:raise ValueError(f'{asset}: {key} under-resolution')
                dims=list(im.size)
            path.write_bytes(raw);maps[key]={'file':path.name,'sha256':digest(path),'dimensions':dims}
    data={'asset':asset,'source':url,'assetPage':f'https://ambientcg.com/a/{asset}','license':'CC0-1.0','licenseUrl':'https://docs.ambientcg.com/license/','archiveSha256':hashlib.sha256(content).hexdigest(),'images':maps}
    report.write_text(json.dumps(data,indent=2)+'\n')
    print(asset,'OK',flush=True)
    return prepare_lods(folder,data)
def prepare_lods(folder,data):
    # Resample actual CC0 maps, preserving originals and recording derived digests.
    data['lodImages']={}
    for lod,res in [('near',1024),('mid',512),('far',256)]:
        dest=folder/'lod'/lod;dest.mkdir(parents=True,exist_ok=True)
        images={}
        for key,row in data['images'].items():
            if key=='height':continue
            with Image.open(folder/row['file']) as im:
                im.thumbnail((res,res),Image.Resampling.LANCZOS)
                p=dest/row['file'];im.save(p,quality=90 if key=='normal' else 88,subsampling=0)
                images[key]={'file':str(p.relative_to(folder)),'sha256':digest(p),'dimensions':list(im.size)}
        data['lodImages'][lod]=images
    (folder/'source.json').write_text(json.dumps(data,indent=2)+'\n')
    return data
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--recipes',type=pathlib.Path,default=HERE/'recipes.json');p.add_argument('--keys',nargs='*');a=p.parse_args()
    recipes=json.loads(a.recipes.read_text())
    keys=set(a.keys if a.keys is not None else recipes['revisionKeys'])
    known={r['key'] for r in recipes['items']}
    if not keys or not keys<=known:raise ValueError(f'Invalid/empty recipe keys: {sorted(keys-known)}')
    sources=sorted({r['source'] for r in recipes['items'] if r['key'] in keys})
    print(f'Downloading {len(sources)} sources for {len(keys)} recipes: {sorted(keys)}',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e: results=list(e.map(lambda asset:fetch(asset,a.output),sources))
    (a.output/'manifest.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
