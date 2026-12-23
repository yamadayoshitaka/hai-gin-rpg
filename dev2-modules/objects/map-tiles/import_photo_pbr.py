"""Import actual CC0 photographic PBR maps from ambientCG; never synthesize colors.
Candidate only. No registry or approved asset mutation.
"""
import io,json,hashlib,urllib.request,zipfile,os,time
from pathlib import Path
from PIL import Image
ROOT=Path('/tmp/dev2-photo-pbr')
REGISTRY=Path(__file__).resolve().parents[1]/'registry.json'
def registered_sources():
    rows=json.loads(REGISTRY.read_text())['items']
    return {r['tileId']:r['materialSource'] for r in rows if r.get('categoryId')=='map_tile' and r.get('active') is True and r.get('approved') is True and r.get('materialLicense')=='CC0-1.0' and r.get('materialSource')}
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'SilverReign-DEV2-PBR/1.0'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req,timeout=120) as r:return r.read()
        except (OSError, TimeoutError) as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (408,429,500,502,503,504):raise
            if attempt==4:raise
            print(f'Fetch retry {attempt+1}/4: {exc}',flush=True)
            time.sleep(2**attempt)
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    entries=[]; failures=[]; cache={}
    sources=json.loads(os.environ['DEV2_PBR_SOURCES']) if os.environ.get('DEV2_PBR_SOURCES') else registered_sources()
    for tile,asset in sources.items():
        try:
            url=f'https://ambientcg.com/get?file={asset}_1K-JPG.zip'
            if asset not in cache:cache[asset]=fetch(url)
            archive=zipfile.ZipFile(io.BytesIO(cache[asset]))
            folder=ROOT/tile;folder.mkdir(exist_ok=True)
            maps={}
            for kind,suffix in [('basecolor','_Color.jpg'),('normal','_NormalGL.jpg'),('roughness','_Roughness.jpg'),('height','_Displacement.jpg')]:
                names=[n for n in archive.namelist() if n.endswith(suffix)]
                if not names:
                    if kind in ('basecolor','normal','roughness'):raise ValueError('missing '+kind)
                    continue
                with Image.open(io.BytesIO(archive.read(names[0]))) as im:
                    im=im.convert('RGB' if kind in ('basecolor','normal') else 'L')
                    if im.width!=im.height or im.width<512:raise ValueError('invalid source dimensions')
                    im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
                    dest=folder/(kind+'.jpg');im.save(dest,quality=94 if kind=='normal' else 90,subsampling=0)
                    maps[kind]={'path':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':list(im.size)}
            entries.append({'tileId':tile,'sourceAsset':asset,'sourceUrl':url,'license':'CC0-1.0','licenseUrl':'https://ambientcg.com/index.php?title=License','maps':maps,'approved':False})
        except Exception as e:
            failures.append({'tileId':tile,'error':str(e)})
    (ROOT/'manifest.json').write_text(json.dumps({'entries':entries,'failures':failures,'status':'unapproved'},indent=2))
    print(json.dumps({'success':len(entries),'failures':failures}))
    if not entries:raise SystemExit('No photographic PBR candidates imported')
if __name__=='__main__':main()
