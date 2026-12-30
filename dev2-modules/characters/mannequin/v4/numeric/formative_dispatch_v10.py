"""Ordered, replayable formative dispatch connecting V9 and V10 controls.

Every native V10 value uses the actual shape/material stage; no reference images
are accepted. This is the numeric backend for future projection-based regression,
not an authorization or implementation of automatically fitting a portrait.
"""
import argparse,json,math,shutil,tempfile
from pathlib import Path
import unified_numeric_dispatch_v9 as v9
import eye_lip_formative_v10 as eye_lip
import nose_brow_formative_v10 as nose_brow
import hair_formative_v10 as hair
import material_depth_v10 as depth
from audit_glb import audit
from complete_face_controls import digest

ORDER=('eye_lip','nose_brow','hair_section','depth_material')
MODULES=dict(zip(ORDER,(eye_lip,nose_brow,hair,depth)))
def new_registry():
    regs={}
    for stage,module in MODULES.items():
        raw=module.LIMITS if stage=='hair_section' else module.REGISTRY
        keys={}
        for key,r in raw.items():
            if stage=='hair_section':lo,hi=r;default=module.DEFAULT[key]
            elif stage=='depth_material':lo,hi=r;default=module.DEFAULTS[key]
            else:lo,hi,default=r
            if not all(math.isfinite(float(v)) for v in (lo,hi,default)) or not lo<=default<=hi:raise ValueError(key)
            obs='appearance_requires_actual_render' if stage=='depth_material' or key.startswith('material.') or key=='part_shadow' else 'requires_anatomical_multiview'
            keys[stage+':'+key]={'stage':stage,'native_id':key,'minimum':lo,'maximum':hi,'default':default,
                'observation':obs,'activation':'fresh upstream GLB + stage profile; joint constraints may reject'}
        regs[stage]=keys
    return regs
def catalog(editable,neutral,master):
    old=v9.catalog(editable,neutral,master);controls=old['controls'].copy()
    for d in new_registry().values():
        if set(d)&set(controls):raise ValueError('Duplicate namespaced control')
        controls.update(d)
    return {**old,'version':'formative-dispatch-v10','controls':controls,'active_count':len(controls),
       'new_v10_counts':{k:len(v) for k,v in new_registry().items()},'full_image_regression_connected':False}
def partition(values,spec):
    if not isinstance(values,dict):raise ValueError('Expected values mapping')
    out={}
    for name,value in values.items():
        s=spec['controls'].get(name)
        if s is None or isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or not s['minimum']<=value<=s['maximum']:
            raise ValueError('Invalid numeric entry: '+name)
        out.setdefault(s['stage'],{})[s['native_id']]=value
    return out
def run(editable,neutral,master,profile_file,output,receipt):
    output,receipt=Path(output),Path(receipt)
    if output.exists() or receipt.exists():raise ValueError('Fresh output and receipt required')
    spec=catalog(editable,neutral,master);p=json.loads(Path(profile_file).read_text())
    if set(p)!={'purpose','values'} or p['purpose']!='reference_independent_formative_test':
        raise ValueError('Only reference-independent formative proof allowed')
    groups=partition(p['values'],spec);reports={}
    with tempfile.TemporaryDirectory(prefix='v10_',dir=str(output.parent)) as t:
        t=Path(t);path=Path(editable)
        prior={k:v for k,v in p['values'].items() if spec['controls'][k]['stage'] not in ORDER}
        if prior:
            f=t/'legacy_profile.json';f.write_text(json.dumps({'purpose':p['purpose'],'values':prior}))
            d=t/'legacy.glb';r=t/'legacy_receipt.json'
            v9.run(editable,neutral,master,f,d,r);path=d;reports['v9']=json.loads(r.read_text())
        for stage in ORDER:
            if stage not in groups:continue
            # Explicitly use the same default values in catalogue and invocation.
            defaults={s['native_id']:s['default'] for s in new_registry()[stage].values()}
            complete={**defaults,**groups[stage]}
            d=t/(stage+'.glb');r=t/(stage+'.json')
            result=MODULES[stage].run(path,d,r,complete);reports[stage]=json.loads(r.read_text())
            if path.parent==t:path.unlink()
            path=d
        a=audit(path)
        if a['errors']:raise ValueError(a['errors'])
        shutil.copyfile(path,output)
    result={'source_sha256':digest(editable),'output_sha256':digest(output),'profile':p,
       'catalogue_count':spec['active_count'],'new_v10_counts':spec['new_v10_counts'],
       'executed_stages':list(reports),'stages':reports,'structural':{**a,'file':output.name},
       'approved':False,'reference_images_used':False,'image_regression_started':False,
       'limitations':['Registered numeric route only: no all-ID image residual optimizer','New corrective section geometry uses legacy deformed input; arbitrary combinations can be rejected','Original distinct neutral input retained']}
    receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2));return result
if __name__=='__main__':
    a=argparse.ArgumentParser();sp=a.add_subparsers(dest='cmd',required=True)
    c=sp.add_parser('catalog');r=sp.add_parser('run')
    for k in ('editable','neutral','master','output'):c.add_argument(k)
    for k in ('editable','neutral','master','profile_file','output','receipt'):r.add_argument(k)
    p=vars(a.parse_args());cmd=p.pop('cmd')
    if cmd=='catalog':
        o=Path(p.pop('output'))
        if o.exists():raise ValueError('Fresh output required')
        s=catalog(**p);o.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')))
        print(json.dumps({'count':s['active_count'],'v10':s['new_v10_counts']}))
    else:
        s=run(**p);print(json.dumps({'output_sha256':s['output_sha256'],'executed_stages':s['executed_stages'],'structural':s['structural']},ensure_ascii=False))
