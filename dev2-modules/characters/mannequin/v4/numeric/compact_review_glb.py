"""Export an immutable review GLB, retaining every active morph and full render data.
The original editable common/candidate remains untouched. Unsupported glTF
structures fail closed. Exact effective geometry and material audit is mandatory.
"""
import argparse, hashlib, json
from pathlib import Path
from audit_anatomy_glb_v4 import glb
from numeric_core import pack
from audit_candidate_equivalence import verify
from audit_glb import audit

def compact(src,dst,report):
    src,dst,report=map(lambda q:Path(q).resolve(),(src,dst,report))
    if len({src,dst,report})!=3 or dst.exists() or report.exists():raise ValueError('Separate fresh review output paths required')
    original_hash=hashlib.sha256(src.read_bytes()).hexdigest();d,b=glb(src)
    if len(d['buffers'])!=1 or d.get('animations') or any('weights' in n for n in d['nodes']):raise ValueError('Unsupported animated/node-weighted input')
    if set(d.get('extensionsUsed',[]))-{'KHR_materials_clearcoat','KHR_materials_specular','KHR_materials_sheen'}:raise ValueError('Unsupported extension references')
    ids=set();slots=active=0
    for m in d['meshes']:
        weights=m.get('weights',[]);keep=[i for i,v in enumerate(weights) if v!=0.0];slots+=len(weights);active+=len(keep)
        names=m.get('extras',{}).get('targetNames',[])
        if len(names)!=len(weights):raise ValueError('Missing morph target metadata')
        for p in m['primitives']:
            if p.get('extensions'):raise ValueError('Unsupported primitive extensions')
            ids.update(p['attributes'].values())
            if 'indices' in p:ids.add(p['indices'])
            ts=p.get('targets',[])
            if len(ts)!=len(weights):raise ValueError('Morph target count mismatch')
            if keep:
                p['targets']=[ts[j] for j in keep]
                for t in p['targets']:ids.update(t.values())
            else:p.pop('targets',None)
        if keep:
            m['weights']=[weights[j] for j in keep];m.setdefault('extras',{})['targetNames']=[names[j] for j in keep]
        else:
            m.pop('weights',None);m.get('extras',{}).pop('targetNames',None)
    for skin in d.get('skins',[]):
        if 'inverseBindMatrices' in skin:ids.add(skin['inverseBindMatrices'])
    old_ac=d['accessors'];accessor_map={v:i for i,v in enumerate(sorted(ids))};d['accessors']=[old_ac[j] for j in sorted(ids)]
    for m in d['meshes']:
        for p in m['primitives']:
            p['attributes']={k:accessor_map[v] for k,v in p['attributes'].items()}
            if 'indices' in p:p['indices']=accessor_map[p['indices']]
            if 'targets' in p:p['targets']=[{k:accessor_map[v] for k,v in t.items()} for t in p['targets']]
    for s in d.get('skins',[]):
        if 'inverseBindMatrices' in s:s['inverseBindMatrices']=accessor_map[s['inverseBindMatrices']]
    refs=set()
    for a in d['accessors']:
        if 'bufferView' in a:refs.add(a['bufferView'])
        if 'sparse' in a:refs.update(a['sparse'][k]['bufferView'] for k in ('indices','values'))
    for i in d['images']:
        if 'bufferView' not in i:raise ValueError('External image not permitted')
        refs.add(i['bufferView'])
    old_views=d['bufferViews'];view_map={v:i for i,v in enumerate(sorted(refs))};views=[];new=bytearray()
    for j in sorted(refs):
        v=dict(old_views[j]);o=v.get('byteOffset',0);n=v['byteLength']
        if v['buffer']!=0 or o+n>len(b):raise ValueError('Invalid BIN reference')
        new.extend(b'\0'*(-len(new)%4));v['byteOffset']=len(new);new.extend(b[o:o+n]);views.append(v)
    for a in d['accessors']:
        if 'bufferView' in a:a['bufferView']=view_map[a['bufferView']]
        if 'sparse' in a:
            for k in ('indices','values'):a['sparse'][k]['bufferView']=view_map[a['sparse'][k]['bufferView']]
    for i in d['images']:i['bufferView']=view_map[i['bufferView']]
    d['bufferViews']=views
    # This file is a rendered-profile inspection object, not an editable base.
    d['extras']={'review_only':True,'approved':False,'source_candidate_sha256':original_hash,'active_morph_slots':active,'original_morph_slots':slots}
    pack(d,new,dst);eq=verify([src,dst]);structure=audit(dst)
    if structure['errors'] or hashlib.sha256(src.read_bytes()).hexdigest()!=original_hash:raise ValueError('Review export validation failed')
    result={'source_sha256':original_hash,'review_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'original_size':src.stat().st_size,'review_size':dst.stat().st_size,'active_morph_slots':active,'original_morph_slots':slots,'scope':'fixed-profile review only; not a replacement for editable original','equivalence':eq,'structural':structure,'approved':False}
    report.write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');p.add_argument('report');a=p.parse_args();print(json.dumps(compact(a.source,a.output,a.report),indent=2))
