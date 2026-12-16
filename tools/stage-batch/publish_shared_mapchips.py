"""Build missing/stale registered outdoor map chips and publish a single shared catalog.
Run on a restored Pages snapshot. Never replace unrelated castle/character files."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from register_models import inspect
HERE=Path(__file__).resolve().parent
TILES=['grass','soil','straight','corner','cross','junction','slope','hill','river','riverbank','cliff','sea','shore','deepsea','mountain','valley']
TREES=['oak','pine','birch','cedar','willow']
NAMES={**dict(zip(['tile-'+x for x in TILES],['草原','土','直線道路','曲がり角','交差点','分岐','坂','丘','川','川岸','崖','海','浅瀬','深海','山','谷'])),**dict(zip(['tree-'+x for x in TREES],['オーク','松','白樺','杉','柳'])),'rock-review':'岩','bush-review':'茂み'}
EXTRA={'tile-mud':'泥道','tile-farm':'農地','tile-rice_paddy':'水田','tile-garden':'庭園','tile-courtyard':'中庭','tile-beach':'砂浜'}
NAMES.update(EXTRA)
IDS=list(NAMES)
def digest(paths):
    h=hashlib.sha256()
    for p in paths:h.update(p.read_bytes())
    return h.hexdigest()
def matches(row,ident):
    return any(isinstance(s,str) and (s==ident or ident in s.split('?')[0].split('/')) for s in (row.get('id'),row.get('url'),row.get('glb')))
def main():
    a=argparse.ArgumentParser()
    a.add_argument('pages',type=Path);a.add_argument('--specs',type=Path,required=True)
    args=a.parse_args();root=args.pages.resolve();out=root/'stage-output';catalog=out/'review-catalog.json'
    data=json.loads(catalog.read_text());jobs={j['id']:j for j in json.loads((args.specs/'jobs.json').read_text())}
    existing=data['models'];rows=[];changed=[];source=os.environ.get('NATURE_SOURCE','')
    texture_size='1024'
    # Derive new tile specifications from the registered grass template.
    base_job=jobs['tile-grass']
    for ident in IDS:
        if ident in EXTRA and ident not in jobs:
            spec_data=json.loads((args.specs/base_job['source']).read_text())
            spec_data['pattern']=ident.removeprefix('tile-')
            spec_data['kind']='tile'
            spec_data['seed']=71+sum(map(ord,ident))
            generated=args.specs/(ident+'.json')
            generated.write_text(json.dumps(spec_data,ensure_ascii=False,sort_keys=True))
            jobs[ident]={**base_job,'id':ident,'source':generated.name}
        job=jobs[ident];spec=args.specs/job['source'];generator=HERE/('terrain_blender.py' if job['kind']=='terrain' else 'prop_blender.py')
        files=[spec,generator,HERE/'nature_textures.py']
        if job['kind']=='terrain':files.extend([HERE/'building_parts.py',HERE/'lod_blender.py'])
        fingerprint=hashlib.sha256((digest(files)+texture_size).encode()).hexdigest()
        rel=f'{ident}/shared-mapchip/model.glb';dest=out/rel
        old=next((x for x in existing if x.get('id')==ident and x.get('shared_mapchip')),None)
        valid=old and old.get('source_key')==fingerprint and dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==old.get('sha256')
        if job['kind']=='terrain':valid=valid and all((dest.parent/f'lod-{level}.glb').is_file() for level in (1,2))
        if not valid:
            # Reuse the already-generated identical tree GLB from the preceding preview.
            legacy=root/'world-preview/nature'/f'{ident}.glb'
            legacy_key=root/'world-preview/nature/source-key.txt'
            oldkey=digest([HERE/'prop_blender.py',HERE/'nature_textures.py',*(args.specs/f'tree-{n}.json' for n in TREES)])
            reuse=ident.startswith('tree-') and legacy.is_file() and legacy_key.is_file() and legacy_key.read_text().strip()==oldkey
            dest.parent.mkdir(parents=True,exist_ok=True)
            if reuse:shutil.copy2(legacy,dest)
            else:
                with tempfile.TemporaryDirectory(prefix='mapchip-') as temp:
                    env={**os.environ,'NATURE_TEXTURE_SIZE':texture_size}
                    subprocess.run(['blender','--background','--python-exit-code','1','--python',str(generator),'--',str(spec.resolve()),temp],check=True,env=env,timeout=900)
                    produced=Path(temp)/('terrain-review.glb' if job['kind']=='terrain' else 'prop-review.glb')
                    shutil.copy2(produced,dest)
                    if job['kind']=='terrain':
                        subprocess.run(['blender','--background','--python-exit-code','1','--python',str(HERE/'lod_blender.py'),'--',str(Path(temp)/'terrain-review.blend'),temp],check=True,env=env,timeout=900)
                        for level in (1,2):
                            candidate=Path(temp)/f'lod-{level}.glb'
                            if inspect(candidate)['triangles']<1:raise ValueError(f'Empty LOD: {ident}/{level}')
                            shutil.copy2(candidate,dest.parent/candidate.name)
            changed.append(ident)
        meta=inspect(dest)
        if meta['triangles']<1 or meta['texture_count']<1:raise ValueError(f'Missing geometry/materials: {ident}: {meta}')
        rows.append(dict(id=ident,name=ident,display_name=NAMES[ident],url=rel,shared_mapchip=True,source_branch='stage-asset-batch-v2',source_commit=source,source_key=fingerprint,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),status='review_only',**meta))
        if job['kind']=='terrain':
            rows[-1]['lod_variants']={str(level):f'{ident}/shared-mapchip/lod-{level}.glb' for level in (1,2)}
        print('SHARED MAPCHIP',ident,meta['triangles'],meta['bytes'],flush=True)
    # Keep original castle, state variants and unrelated assets unchanged.
    data['models']=[x for x in existing if not any(matches(x,i) for i in IDS)]+rows
    # Original town uses tree-review; alias the registered oak, never a second tree model.
    oak=next(x for x in rows if x['id']=='tree-oak')
    data['models']=[x for x in data['models'] if not matches(x,'tree-review')]
    data['models'].append({**oak,'id':'tree-review','name':'tree-review','display_name':'樹木（オーク）','alias_of':'tree-oak'})
    tmp=catalog.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2));tmp.replace(catalog)
    print('REGISTERED',len(rows),'REBUILT',changed,flush=True)
if __name__=='__main__':main()
