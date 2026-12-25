"""Fetch licensed ambientCG CC0 PBR maps; source creation technique is not necessarily photographic."""
import argparse, concurrent.futures, hashlib, io, json, pathlib, time, urllib.error, urllib.request, zipfile
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def generate_road_maps(folder):
    """Explicitly authored fallback for Ground039 only; never mislabel as CC0 photo."""
    import math, random
    from PIL import Image, ImageFilter
    size=1024
    rng=random.Random(39039)
    # Revision 4: distinct compacted tracks, granular aggregates and sparse pebbles.
    low=Image.new('L',(64,64))
    low.putdata([rng.randrange(75,190) for _ in range(64*64)])
    low=low.resize((size,size),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(15))
    medium=Image.new('L',(256,256))
    medium.putdata([rng.randrange(60,200) for _ in range(256*256)])
    medium=medium.resize((size,size),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    lpx=list(low.getdata());mpx=list(medium.getdata())
    height=Image.new('L',(size,size));color=Image.new('RGB',(size,size))
    heights=[];colors=[]
    for y in range(size):
        v=y/size
        for x in range(size):
            u=x/size
            idx=y*size+x
            # Two worn wheel paths run longitudinally along the tile.
            rut=sum(math.exp(-((u-c)/.055)**2) for c in (.30,.70))
            grit=rng.gauss(0,17)
            # Sparse deterministic angular gravel: individual grains must be visible
            # in the near-LOD, while keeping road ruts visibly compacted.
            cx=x//11;cy=y//11
            seed=((cx*73856093)^(cy*19349663)^39039)&0xffffffff
            has_stone=(seed%17)<3
            ox=(seed>>8)%9+1;oy=(seed>>16)%9+1
            radius=1.5+(seed%4)*.65
            stone=has_stone and (x%11-ox)**2+(y%11-oy)**2<radius*radius
            height_boost=24 if stone else 0
            h=max(0,min(255,round(124+(lpx[idx]-128)*.52+(mpx[idx]-128)*.32+grit-29*rut+height_boost)))
            heights.append(h)
            base=max(0,min(255,round(108+(lpx[idx]-128)*.46+(mpx[idx]-128)*.34+grit*.78-13*rut)))
            if stone:
                shade=27+(seed%37)
                colors.append((min(255,base+shade),min(255,round(base*.98+shade*.82)),min(255,round(base*.84+shade*.7))))
            else:
                colors.append((min(255,round(base*1.14)),round(base*.92),round(base*.72)))
    height.putdata(heights);color.putdata(colors)
    # Tangent-space normal map computed from the actual heightfield.
    normal=Image.new('RGB',(size,size));normals=[]
    for y in range(size):
        for x in range(size):
            k=y*size+x
            dx=(heights[y*size+min(size-1,x+1)]-heights[y*size+max(0,x-1)])/255
            dy=(heights[min(size-1,y+1)*size+x]-heights[max(0,y-1)*size+x])/255
            nx=-dx*2.5;ny=-dy*2.5
            norm=math.sqrt(nx*nx+ny*ny+1)
            normals.append(tuple(max(0,min(255,round((v/norm*.5+.5)*255))) for v in (nx,ny,1)))
    normal.putdata(normals)
    rough=Image.new('L',(size,size))
    rough.putdata([max(0,min(255,round(205+(h-126)*.12))) for h in heights])
    maps={}
    for key,img in [('color',color),('height',height),('normal',normal),('roughness',rough)]:
        path=folder/(key+'.jpg')
        img.save(path,'JPEG',quality=93,subsampling=0)
        maps[key]={'file':path.name,'sha256':digest(path),'dimensions':[size,size]}
    data={'asset':'Ground039','source':'generated:SilverReign/compacted-earth-road-v2',
          'assetPage':None,'license':'original-generated-by-project',
          'licenseUrl':None,'archiveSha256':None,'images':maps,
          'provenance':'Locally generated PBR textures; NOT ambientCG photography or a downloaded CC0 asset.'}
    (folder/'source.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Ground039: ORIGINAL_GENERATED_ROAD_PBR',flush=True)
    return prepare_lods(folder,data)

def fetch(asset,root):
    url=f'https://ambientcg.com/get?file={asset}_1K-JPG.zip'
    folder=root/asset; folder.mkdir(parents=True,exist_ok=True)
    report=folder/'source.json'
    if report.exists():
        data=json.loads(report.read_text())
        if all((folder/v['file']).exists() and digest(folder/v['file'])==v['sha256'] for v in data['images'].values()):return prepare_lods(folder,data)
    if asset=='Ground039':
        return generate_road_maps(folder)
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
