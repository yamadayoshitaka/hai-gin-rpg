"""Index actual master GLBs, castle/town components and live procedural recipes."""
import argparse,collections,hashlib,json,re,struct
from pathlib import Path
def glb_json(p):
    with p.open('rb') as f:
        magic,v,size=struct.unpack('<4sII',f.read(12));n,kind=struct.unpack('<I4s',f.read(8))
        if magic!=b'glTF' or v!=2 or kind!=b'JSON' or size!=p.stat().st_size:raise ValueError(str(p))
        return json.loads(f.read(n))
def main(root):
    stage=root/'stage-output';master=stage/'object-master.json';d=json.loads(master.read_text());rows=[];seen=set()
    def add(e):
        if e['id'] in seen:return
        seen.add(e['id']);rows.append(e)
    for e in d['models']:
        p=(stage/e['url']).resolve()
        if not p.is_file():raise FileNotFoundError(p)
        add(dict(e,backend='glb',name=e.get('display_name') or e.get('name') or e['id']))
        # Embedded named geometry is real, not a newly invented independent model.
        if e.get('category') not in ('building','prop','building_component') and not re.search('castle|house|inn|church|shop|manor',e['id']):continue
        if p.suffix.lower()!='.glb':continue
        doc=glb_json(p);groups=collections.defaultdict(list)
        for i,n in enumerate(doc.get('nodes',[])):
            if 'mesh' not in n:continue
            extras=n.get('extras') or {};name=n.get('name','')
            if not name or extras.get('furniture_assembly') is not None:continue
            key=re.sub(r'[._-]\d+$','',name)
            groups[key].append(i)
        for key,indices in groups.items():
            h=hashlib.sha256((e['id']+'|'+key).encode()).hexdigest()[:18]
            add({'id':'component-'+h,'name':key,'category':'建物・小物部品','backend':'glb_nodes','url':e['url'],'source_id':e['id'],'node_indices':indices,'instance_count':len(indices)})
    for pack in d.get('assembly_packs',[]):
        for e in pack['assemblies']:
            add(dict(e,name=e.get('assembly') or e['id'],category='城の家具・小物',backend='glb_pack',url=pack['pack']))
    for e in d.get('runtime_definitions',[]):
        add(dict(e,id='runtime:'+e['id'],runtime_id=e['id'],name=e.get('name') or e['id'],category='本編・独自生成',backend='procedural'))
    defense=root/'world-preview/src/world-town-defenses.mjs'
    if defense.is_file():
        for ident,name,group in re.findall(r"\{id:'([^']+)',name:'([^']+)',group:'([^']+)'\}",defense.read_text()):
            add({'id':ident,'name':name,'category':'城下町・防御施設','backend':'world_defense','source':'world-preview/src/world-town-defenses.mjs','group':group})
    # Source-resolved mesh types used by outdoor terrain/forest are linked to their actual shared model entries.
    required=set()
    for file in (root/'silver-reign-field.html',root/'stage-asset-viewer.html',root/'world-preview/src/world-tree-detail.mjs'):
        if file.is_file():required.update(re.findall(r'["\']([a-zA-Z0-9_-]+-review|tile-[a-z-]+|castle-grand-hall-v1)["\']',file.read_text()))
    required.update('tile-'+x for x in ('grass','soil','straight','corner','cross','junction','slope','hill','river','riverbank','cliff','sea','shore','deepsea','mountain','valley'))
    aliases=set()
    for e in d['models']:
        aliases.add(e['id']);aliases.update(Path(e['url']).parts);aliases.add(e.get('name',''))
    missing=sorted(required-aliases)
    # Some literals are category selectors or conditional optional source variants.
    report={'total':len(rows),'by_backend':dict(collections.Counter(x['backend'] for x in rows)),'required_literal_ids':sorted(required),'unresolved_literal_ids':missing,'note':'Embedded components retain original mesh source; procedural recipes are not independent GLBs.'}
    (stage/'object-list-index.json').write_text(json.dumps({'models':rows,'summary':report},ensure_ascii=False,indent=2))
    d['object_list_index']='object-list-index.json';d['summary']['object_list_entries']=len(rows);d['summary']['unresolved_runtime_literal_ids']=missing
    master.write_text(json.dumps(d,ensure_ascii=False,indent=2))
    print('OBJECT LIST',json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
