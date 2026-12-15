"""Split existing static castle GLB into exterior and first-floor assets.
No Blender or original model mutation. Preserve transforms and referenced PBR data."""
import copy, hashlib, json, re, struct, sys
from pathlib import Path
EXTERIOR=re.compile(r'outer_wall|north_wall|south_wall|facade|tower_(?:wall|crown|cornice|merlon|spire)|spire_|window_(?:sill|lintel|bar|frame|jamb|ledge)|gate_(?:lintel|column|capital|bar|crossbar)|castle_gate|balcony|royal_banner|banner_rod|roof_(?:guard|slab)|rooftop|corner_passage_lintel',re.I)
def load(p):
    with p.open('rb') as f:
        magic,version,length=struct.unpack('<4sII',f.read(12))
        assert magic==b'glTF' and version==2, p
        n,t=struct.unpack('<II',f.read(8)); assert t==0x4e4f534a
        doc=json.loads(f.read(n)); n,t=struct.unpack('<II',f.read(8)); assert t==0x004e4942
        data=f.read(n)
    return doc,data
def split(doc,data,kind):
    d=copy.deepcopy(doc); nodes=d['nodes']; parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
    def chain(i):
        while True:
            yield nodes[i]
            if i not in parents:break
            i=parents[i]
    def selected(i):
        n=nodes[i]
        if 'mesh' not in n:return False
        ancestry=list(chain(i)); name=' '.join(x.get('name','') for x in ancestry)
        mesh=d['meshes'][n['mesh']]
        name+=' '+mesh.get('name','')
        floor=next((str(x.get('extras',{}).get('floor_label','')) for x in ancestry if x.get('extras',{}).get('floor_label') is not None and 'floor_label' in x.get('extras',{})),None)
        if floor is None:
            floor='1F' if any(re.match(r'^floor[_-]2(?:[._-]|$)',x.get('name','')) for x in ancestry) else ''
        outside=bool(EXTERIOR.search(name)) or (floor=='Roof' and 'stone_floor' in name)
        if floor in ('B1','B2'):outside=False
        return outside if kind=='surface' else floor=='1F' and not outside
    chosen={i for i in range(len(nodes)) if selected(i)}
    if len(chosen)<3:raise ValueError(f'{kind}: insufficient named meshes ({len(chosen)})')
    keep=set(chosen)
    for i in chosen:
        while i in parents:i=parents[i];keep.add(i)
    def subset(key,ids):
        old=d.get(key,[]); ids=sorted(ids); remap={v:i for i,v in enumerate(ids)};d[key]=[old[i] for i in ids];return remap
    nm=subset('nodes',keep)
    for old,i in nm.items():
        n=d['nodes'][i];n['children']=[nm[x] for x in n.get('children',[]) if x in nm]
        if not n['children']:n.pop('children',None)
        if old not in chosen:n.pop('mesh',None)
        n.pop('skin',None);n.pop('camera',None);n.pop('extensions',None)
    for scene in d.get('scenes',[]):scene['nodes']=[nm[i] for i in scene.get('nodes',[]) if i in nm]
    for k in ('animations','skins','cameras'):d.pop(k,None)
    mm=subset('meshes',{n['mesh'] for n in d['nodes'] if 'mesh' in n})
    for n in d['nodes']:
        if 'mesh' in n:n['mesh']=mm[n['mesh']]
    ps=[p for m in d['meshes'] for p in m['primitives']]
    aa=set(); ma=set()
    for p in ps:
        aa.update(p['attributes'].values())
        if 'indices' in p:aa.add(p['indices'])
        if 'material' in p:ma.add(p['material'])
        for t in p.get('targets',[]):aa.update(t.values())
        if 'KHR_draco_mesh_compression' in p.get('extensions',{}):raise ValueError('compressed primitive unsupported')
    am=subset('accessors',aa); matmap=subset('materials',ma)
    for p in ps:
        p['attributes']={k:am[v] for k,v in p['attributes'].items()}
        if 'indices' in p:p['indices']=am[p['indices']]
        if 'material' in p:p['material']=matmap[p['material']]
        if 'targets' in p:p['targets']=[{k:am[v] for k,v in t.items()} for t in p['targets']]
    def texture_refs(obj):
        if isinstance(obj,dict):
            for k,v in obj.items():
                if k.lower().endswith('texture') and isinstance(v,dict) and isinstance(v.get('index'),int):yield v
                else:yield from texture_refs(v)
        elif isinstance(obj,list):
            for v in obj:yield from texture_refs(v)
    refs=list(texture_refs(d.get('materials',[]))); tm=subset('textures',{x['index'] for x in refs})
    for x in refs:x['index']=tm[x['index']]
    im=set();sa=set()
    for t in d['textures']:
        if 'source' in t:im.add(t['source'])
        if 'sampler' in t:sa.add(t['sampler'])
        for ext in t.get('extensions',{}).values():
            if isinstance(ext,dict) and 'source' in ext:im.add(ext['source'])
    imap=subset('images',im);smap=subset('samplers',sa)
    for t in d['textures']:
        if 'source' in t:t['source']=imap[t['source']]
        if 'sampler' in t:t['sampler']=smap[t['sampler']]
        for ext in t.get('extensions',{}).values():
            if isinstance(ext,dict) and 'source' in ext:ext['source']=imap[ext['source']]
    vr=[a for a in d['accessors']+d['images'] if 'bufferView' in a]
    for a in d['accessors']:
        if 'sparse' in a:vr.extend([a['sparse']['indices'],a['sparse']['values']])
    vm=subset('bufferViews',{v['bufferView'] for v in vr})
    for v in vr:v['bufferView']=vm[v['bufferView']]
    out=bytearray()
    for v in d['bufferViews']:
        assert v.get('buffer',0)==0 and not v.get('extensions'), 'unsupported buffer compression'
        out.extend(b'\0'*(-len(out)%4));start=v.get('byteOffset',0);size=v['byteLength']
        v['byteOffset']=len(out);out.extend(data[start:start+size])
    out.extend(b'\0'*(-len(out)%4));d['buffers']=[{'byteLength':len(out)}]
    for k in ('accessors','materials','textures','images','samplers','bufferViews'):
        if not d.get(k):d.pop(k,None)
    raw=json.dumps(d,separators=(',',':')).encode();raw+=b' '*(-len(raw)%4)
    blob=struct.pack('<4sII',b'glTF',2,12+8+len(raw)+8+len(out))+struct.pack('<II',len(raw),0x4e4f534a)+raw+struct.pack('<II',len(out),0x004e4942)+out
    return blob,len(chosen)
def main(root):
    # Mirror castleRegisteredModel selection in the original exploration viewer.
    rows=[]
    for path in ('stage-output/review-catalog.json','assets/stage-models/review-catalog.json','assets/stage-models/manifest.json'):
        catalog=root/path
        if not catalog.is_file():continue
        raw=json.loads(catalog.read_text())
        for x in raw.get('models',raw.get('assets',[])):
            rel=x.get('url') or x.get('glb')
            if rel:rows.append((x,catalog,rel))
    dedup={}
    for x,cat,rel in reversed(rows):dedup[x.get('id') or str((cat.parent/rel).resolve())]=(x,cat,rel)
    target='castle-grand-hall-v1'
    matches=[(x,cat,rel) for x,cat,rel in dedup.values() if any(v==target or target in v.split('?')[0].split('/') for v in (x.get('id'),x.get('name'),rel) if isinstance(v,str))]
    if not matches:raise RuntimeError('Registered castle is missing')
    entry,catalog,exact=max(matches,key=lambda q:(100 if re.search(r'/materials/material-review\.glb$',q[2],re.I) else 0)+(10 if q[0].get('id')==target else 0)+(5 if q[0].get('lod_variants') else 0))
    output=root/'world-preview/castle';output.mkdir(parents=True,exist_ok=True)
    # Prefer exact full geometry and preserve original surface shape. LOD is fallback if needed.
    candidates=[exact]
    for rel in filter(None,candidates):
        try:
            source=(catalog.parent/rel).resolve();doc,data=load(source)
            results={}
            for kind in ('surface','first-floor'):
                blob,count=split(doc,data,kind)
                if len(blob)>80*1024*1024:raise ValueError(f'{kind}: exceeds 80MB')
                results[kind]=(blob,count)
            for kind,(blob,count) in results.items():
                (output/(kind+'.glb')).write_bytes(blob);print(kind,count,len(blob))
            (output/'manifest.json').write_text(json.dumps({'source':rel,'catalog':str(catalog.relative_to(root)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'model_id':entry.get('id'),'parts':{k:{'nodes':v[1],'bytes':len(v[0])} for k,v in results.items()}},indent=2))
            return
        except Exception as e:print('Castle split candidate failed:',rel,e)
    raise RuntimeError('No source could be split into exterior and first floor; refusing to publish box fallback')
if __name__=='__main__':main(Path(sys.argv[1]))
