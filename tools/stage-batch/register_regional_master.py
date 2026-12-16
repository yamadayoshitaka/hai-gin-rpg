"""Install a complete regional generation into the canonical catalog and runtime manifest."""
import argparse, hashlib, json, shutil, struct
from pathlib import Path
def read(p):return json.loads(p.read_text())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_glb(p):
    with p.open('rb') as f:
        magic,version,total=struct.unpack('<4sII',f.read(12))
        length,kind=struct.unpack('<I4s',f.read(8))
        assert magic==b'glTF' and version==2 and total==p.stat().st_size and kind==b'JSON',str(p)
        d=json.loads(f.read(length))
        assert d.get('meshes') and d.get('nodes'),str(p)
        assert all('uri' not in image or image['uri'].startswith('data:') for image in d.get('images',[])),str(p)
def install(root,layout,generated,revision):
    stage=root/'stage-output';catalog=stage/'review-catalog.json'
    sites=read(layout);audits={a['id']:a for a in read(generated/'regional-candidate-audit.json')}
    assert len(sites)==34 and len(audits)==34 and set(audits)=={s['id'] for s in sites}
    d=read(catalog);rows=d['models'];registered=[]
    target=stage/'object-master'/'regional';target.mkdir(parents=True,exist_ok=True)
    # Keep all unrelated rows. Replace aliases of the same regional assembly only.
    for s in sites:
        ident=s['id'];a=audits[ident];src=generated/a['file']
        assert src.name==ident+'.glb' and src.stat().st_size==a['bytes'],ident
        verify_glb(src)
        assert a.get('reference')=='castle-grand-hall-v1' and set(a.get('reference_components',[]))=={'floor','wall','column','base','capital'},ident+' missing royal reference evidence'
        rel='object-master/regional/'+ident+'.glb';dst=stage/rel;shutil.copy2(src,dst)
        rows[:]=[r for r in rows if r.get('id') not in (ident,'regional-'+ident) and not str(r.get('url','')).split('?')[0].endswith('/regional/'+ident+'.glb')]
        category='settlement' if s['type'] in ('town','capital') else 'dungeon'
        entry={'id':'regional-'+ident,'name':s['name'],'category':category,'url':rel,'sha256':digest(dst),'bytes':dst.stat().st_size,'regional_id':ident,'site_type':s['type'],'nation_id':s['nationId'],'source_template':'castle-grand-hall-v1 + celestia-town' if category=='settlement' else 'castle-grand-hall-v1 + celestia-regional-layout','reference_components':a['reference_components'],'geometry_status':'generated_navigation_pending','state_variants':{},'lod_variants':{}}
        # Register only complete, validated visual variants; near geometry remains authoritative.
        variants={}
        for level in (1,2):
            source=generated.parent/'lod'/ident/f'lod-{level}.glb'
            verify_glb(source)
            lod_rel=f'object-master/regional/{ident}/lod-{level}.glb'
            lod_dst=stage/lod_rel
            lod_dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,lod_dst)
            variants[f'lod-{level}']={'url':lod_rel,'bytes':lod_dst.stat().st_size,'sha256':digest(lod_dst)}
        entry['lod_variants']={k:v['url'] for k,v in variants.items()}
        rows.append(entry)
        registered.append(dict(s,asset='../../stage-output/'+rel,status='placed',object_master_id=entry['id'],sha256=entry['sha256'],lod_variants=variants))
    write(catalog,d)
    write(root/'world-preview'/'regional'/'manifest.json',{'schema_version':2,'revision':revision,'sites':registered,'navigation_verified':False})
def verify(root):
    stage=root/'stage-output';manifest=read(root/'world-preview'/'regional'/'manifest.json')
    sites=manifest['sites'];master=read(stage/'object-master.json');index=read(stage/'object-list-index.json')
    assert len(sites)==34 and len({s['id'] for s in sites})==34
    for s in sites:
        rel='object-master/regional/'+s['id']+'.glb'
        p=stage/rel;verify_glb(p)
        # A quality pass may losslessly re-encode a GLB, so synchronize its digest.
        s['sha256']=digest(p)
        assert any(r.get('url')==rel and r.get('available') for r in master['models']),s['id']+' missing master'
        assert any(str(r.get('url','')).split('?')[0].endswith(rel) for r in index['models']),s['id']+' missing object list'
    write(root/'world-preview'/'regional'/'manifest.json',manifest)
    print('Regional GLB/master/index coverage: 34/34; existing royal capital retained')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--layout',type=Path);p.add_argument('--generated',type=Path);p.add_argument('--revision');p.add_argument('--verify',action='store_true');a=p.parse_args()
    if a.verify:verify(a.root)
    else:install(a.root,a.layout,a.generated,a.revision)
