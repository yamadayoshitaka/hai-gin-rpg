"""Overlay verified objects and quality candidates on the latest successful Pages snapshot.
Never reconstruct the entire site from an older branch or replace gameplay with unreviewed rigs.
"""
import argparse,copy,hashlib,json,os,re,shutil,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stage-batch'))
from publish_object_master import publish,resolve
from merge_object_master_backends import merge
from build_object_list_index import main as build_index
from retire_castle_entry import retire
from register_models import inspect
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def copyfile(s,t):
    t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(s,t)
def read(p):return json.loads(p.read_text())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def safe(root,rel):
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()):raise ValueError('Path escape '+str(rel))
    return p
def glb(p):
    with p.open('rb') as f:
        magic,v,total=struct.unpack('<4sII',f.read(12));n,k=struct.unpack('<I4s',f.read(8))
        if magic!=b'glTF' or v!=2 or total!=p.stat().st_size or k!=b'JSON':raise ValueError(str(p))
        d=json.loads(f.read(n));n,k=struct.unpack('<I4s',f.read(8))
        if k!=b'BIN\0':raise ValueError(str(p))
        return d,f.read(n)
def compact_state(src,dst,stage):
    # Same texture bytes shared across the four state GLBs; no pixel conversion.
    d,b=glb(src);views=d.get('bufferViews',[]);external={}
    used=set()
    def walk(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if k=='bufferView' and isinstance(v,int):used.add(v)
                else:walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    other={k:v for k,v in d.items() if k not in ('images','bufferViews')};walk(other)
    for im in d.get('images',[]):
        if 'bufferView' not in im:continue
        i=im['bufferView'];v=views[i];o=v.get('byteOffset',0);raw=b[o:o+v['byteLength']]
        ext={'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}.get(im.get('mimeType'))
        if not ext or i in used:continue
        path=stage/'object-master'/'state-textures'/(hashlib.sha256(raw).hexdigest()+ext)
        if not path.exists():path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        im.pop('bufferView');im['uri']=os.path.relpath(path,dst.parent).replace(os.sep,'/');external[i]=True
    if not external:copyfile(src,dst);return
    remap={};new=[];blob=bytearray()
    for i,v in enumerate(views):
        if i in external:continue
        if v.get('extensions') or v.get('buffer',0)!=0:raise ValueError('unsupported view')
        o=v.get('byteOffset',0);raw=b[o:o+v['byteLength']];blob.extend(b'\0'*(-len(blob)%4));q=dict(v,byteOffset=len(blob));blob.extend(raw);remap[i]=len(new);new.append(q)
    def rewrite(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if k=='bufferView' and isinstance(v,int):x[k]=remap[v]
                else:rewrite(v)
        elif isinstance(x,list):
            for v in x:rewrite(v)
    rewrite(other);rewrite(d.get('images',[]));d['bufferViews']=new;d['buffers'][0]['byteLength']=len(blob)
    from extract_master_assemblies import write_glb
    write_glb(dst,d,bytes(blob));inspect(dst)
def merge_catalog(stage,authored,town):
    catalog=stage/'review-catalog.json';d=read(catalog);rows=d['models'];ids={e.get('id'):e for e in rows};urls={e.get('url'):e for e in rows};added=[];variants=[]
    if authored and (authored/'review-catalog.json').is_file():
        for source in read(authored/'review-catalog.json')['models']:
            e=copy.deepcopy(source);rel=e.get('url');ident=e.get('id')
            if not rel or not ident:continue
            current=ids.get(ident) or urls.get(rel)
            if current is None:
                src=safe(authored,rel);dst=safe(stage,rel)
                if not src.is_file():continue
                if not dst.exists():copyfile(src,dst)
                e['state_variants']={};e['lod_variants']={};rows.append(e);ids[ident]=e;urls[rel]=e;current=e;added.append(ident)
            # Existing live geometry is kept. LODs only copied if the source is byte-identical.
            src=safe(authored,rel);dst=safe(stage,current['url'])
            if src.is_file() and dst.is_file() and digest(src)==digest(dst):
                for kind in ('state_variants','lod_variants'):
                    for k,v in source.get(kind,{}).items():
                        if k in current.setdefault(kind,{}):continue
                        p=safe(authored,v);q=safe(stage,v)
                        if p.is_file():
                            if not q.exists():copyfile(p,q)
                            current[kind][k]=v
    if town:
        patch=read(town/'world-town-master-patch.json')
        for e in patch['models']:
            rel=e['url'];src=safe(town,rel);dst=safe(stage,rel)
            if e['id'] not in ids:copyfile(src,dst);rows.append(e);ids[e['id']]=e;added.append(e['id'])
        for ident,states in patch['state_variants'].items():
            matches=[e for e in rows if ident==e.get('id') or ident in Path(e.get('url','')).parts]
            if not matches:raise RuntimeError('Missing town source '+ident)
            e=next((e for e in matches if e['url'].endswith('/materials/material-review.glb')),matches[0])
            for k,v in states.items():
                src=safe(town,v);dst=safe(stage,v)
                if not dst.exists() or k not in e.get('state_variants',{}):compact_state(src,dst,stage)
                e.setdefault('state_variants',{})[k]=v;variants.append([ident,k])
            # exact ID aliases point to the same active state URLs
            for other in matches:other.setdefault('state_variants',{}).update(e['state_variants'])
    write(catalog,d);return {'added':added,'states':variants}
def apply_texture_candidates(root,folder,relative):
    report=folder/'texture-report.json';out={'applied':[],'review_only':[]}
    if not report.is_file():return out
    for e in read(report):
        if e.get('status')!='candidate':continue
        src=safe(folder,e['asset']);target=safe(root,relative+'/'+e['asset'])
        if not src.is_file():continue
        passes=e.get('passes') or [e]
        # New UV/normal/roughness maps are visual candidates, not approved runtime replacements.
        lossless=all(all(c.get('pixel_exact') is True for c in p.get('changes',[])) for p in passes)
        if lossless and target.is_file() and e.get('source_sha256')==digest(target) and e.get('candidate_sha256')==digest(src) and src.stat().st_size<=target.stat().st_size:
            copyfile(src,target);out['applied'].append(e['asset'])
        else:out['review_only'].append(e['asset'])
    return out
def main(a):
    root=a.root.resolve();stage=root/'stage-output';report={}
    report['catalog']=merge_catalog(stage,a.authored,a.town)
    # Latest world source only; other pages are restored unchanged.
    copyfile(a.world/'silver-reign-field.html',root/'silver-reign-field.html')
    copyfile(a.source/'stage-asset-viewer.html',root/'stage-asset-viewer.html')
    for p in (a.world/'src').glob('world-*.mjs'):copyfile(p,root/'world-preview/src'/p.name)
    for name in ('environment-clock.mjs','weather-runtime.mjs'):
        copyfile(a.world/'src'/name,root/'world-preview/src'/name)
    for name in ('world-tile-layout.json','eryndor-locations.json'):
        copyfile(a.world/'design/silver-reign'/name,root/'world-preview/design/silver-reign'/name)
    # The source tree's procedural definitions and exact rendering factory travel together.
    for name in ('object-master-definitions.js','object-catalog.js','battle-wide-bridge-clearance.js'):
        copyfile(a.source/'src'/name,root/'src'/name)
    legacy=root/'object-list-legacy.html'
    if not legacy.exists():copyfile(root/'object-list.html',legacy)
    copyfile(a.source/'object-master-viewer.html',root/'object-list.html')
    copyfile(a.source/'object-master-viewer.html',root/'object-master-viewer.html')
    if a.quality:
        for domain,rel in [('objects','stage-output'),('equipment/existing','assets/equipment-studio')]:
            report[domain]=apply_texture_candidates(root,a.quality/domain,rel)
        qout=root/'quality-assets'
        if qout.exists():shutil.rmtree(qout)
        for sub in ('action','vfx','equipment/new'):
            s=a.quality/sub
            if s.is_dir():shutil.copytree(s,qout/sub,dirs_exist_ok=True)
        # Reports include rejected and unadopted candidates, but huge unreviewed duplicate models stay in Actions.
        for sub in ('objects','equipment/existing'):
            p=a.quality/sub/'texture-report.json'
            if p.is_file():copyfile(p,qout/sub/'texture-report.json')
    publish(root,improve=False)
    merge(root,a.definitions)
    build_index(root);retire(root)
    master=read(stage/'object-master.json');assert not master['summary']['missing_references'],master['summary']['missing_references']
    # Runtime-required town IDs are checked from the exact plan rather than optional examples.
    ids=set()
    for e in master['models']:ids.add(e['id']);ids.update(Path(e['url']).parts)
    required=['castle-grand-hall-v1','house-review','inn-review','church-review','weapon_shop-review','item_shop-review','manor-review','tree-review','bush-review','crate-review','barrel-review','bridge-review']
    required+=['tile-'+s for s in ('grass','soil','straight','corner','cross','junction','slope','hill','river','riverbank','cliff','sea','shore','deepsea','mountain','valley')]
    assert not set(required)-ids, sorted(set(required)-ids)
    for p in ('index.html','game.html','body-action-studio.html','stage-asset-viewer.html','silver-reign-field.html','object-list.html','world-preview/action-src/swordsman-quality-v60.mjs','assets/audio/battle/coast.ogg','stage-output/audio/alla-hornpipe.opus'):
        assert (root/p).is_file(),p
    report['master_summary']=master['summary'];report['published_candidates_are_not_runtime_adoption']=True
    write(root/'quality-release-report.json',report)
    print('QUALITY RELEASE',json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--source',type=Path,required=True);p.add_argument('--world',type=Path,required=True);p.add_argument('--definitions',type=Path,required=True);p.add_argument('--authored',type=Path);p.add_argument('--town',type=Path);p.add_argument('--quality',type=Path);main(p.parse_args())
