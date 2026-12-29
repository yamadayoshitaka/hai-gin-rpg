"""Unified, namespaced *formative* numeric dispatcher for Dense/V5-V8.
All current runtime families can be enumerated without guessing IDs. An image
regression coordinator is intentionally not run by this program. Historical
wrong hair-layout IDs are never reactivated. Visibility/companion constraints
are explicit; catalogue availability is not a fitted image or safety proof.
"""
import argparse,json,math,shutil,tempfile
from pathlib import Path
from audit_anatomy_glb_v4 import glb
from complete_face_controls import digest
from audit_glb import audit
import apply_numeric
import appearance_materials
import unified_local_master_v7 as local
import semantic_face_v6 as semantic
import semantic_curves_v7 as curves
import face_material_v6 as material6
import face_material_v7 as material7
import part_material_v8 as material8
from local_mannequin_v5 import PARENT

VERSION='unified-numeric-dispatch-v9'
MATERIAL7_DEFAULTS={'lip_strength':0.,'lip_gain_r':1.,'lip_gain_g':1.,'lip_gain_b':1.,
    'lip_center_y_m':1.4973,'lip_half_width_m':.020,'lip_upper_height_m':.009,
    'lip_lower_height_m':.009,'lip_cupid_m':.0008,'socket_strength':0.,'socket_width_m':.0024}

def catalog(editable,neutral,master):
    if digest(neutral)!=PARENT:raise ValueError('Wrong Dense neutral SHA')
    doc,_=glb(editable);schema=doc['extras']['v4_numeric_schema'];a=schema['controls']
    m=json.loads(Path(master).read_text())
    if m['parent_sha256']!=PARENT:raise ValueError('Wrong local master parent')
    if not all(k in a for k in ('head_width','mouth_upper_shape')):raise ValueError('Legacy schema missing')
    if not schema.get('v8_neutral_binding'):raise ValueError('Neutral V8 binding missing')
    out={}
    def add(stage,key,lo,hi,default,group,unit='normalized',observation='unknown',companion=None):
        name=stage+':'+key
        if name in out:raise ValueError('Duplicate '+name)
        if not all(math.isfinite(float(v)) for v in (lo,hi,default)) or not lo<=default<=hi:raise ValueError('Invalid range '+name)
        out[name]={'stage':stage,'native_id':key,'minimum':lo,'maximum':hi,'default':default,
            'group':group,'unit':unit,'observation':observation,
            'companion_requirement':companion,'regression_dispatch':'numeric_profile_entry_not_calibrated'}
    for k,s in a.items():
        obs=s.get('observation','front_xy_candidate' if s.get('dense_observation') else
            'requires_landmark_or_multiview_calibration')
        if s['type']!='morph':obs='appearance_requires_render'
        add('legacy',k,s['min'],s['max'],s['default'],s.get('group','other'),'normalized',obs)
    for k,s in appearance_materials.specs(doc).items():
        add('legacy',k,s['min'],s['max'],s['default'],s.get('group','appearance'),'material','appearance_requires_render')
    for k,s in m['controls'].items():
        add('local',k,s['min'],s['max'],s['default'],s.get('group',s.get('part','other')),
            s.get('unit','normalized'),s.get('observable','requires_calibration'),
            'nonzero companion rotation/scale' if s.get('operation')=='pivot' else None)
    for k,(lo,hi,unit) in semantic.REGISTRY.items():
        default=1. if 'gain' in k else 0.
        obs='appearance_requires_render' if 'gain' in k else 'requires_landmark_or_multiview_calibration'
        add('semantic',k,lo,hi,default,'semantic',unit,obs)
    for k,s in curves.REGISTRY.items():
        dependent='nonzero same-side bend or tip' if k.endswith(('.spread','.select_inner')) else None
        add('curves',k,s['min'],s['max'],s['default'],s['group'],s['unit'],s['observable'],dependent)
    for k,(lo,hi) in material6.REGISTRY.items():
        # Strength/gain defaults match the neutral/no-change behavior; width
        # parameters require a nonzero corresponding strength.
        default=1. if 'gain' in k else {'upper_rim_width_m':.0011,'lower_rim_width_m':.0008,'brow_shadow_width_m':.0009}.get(k,0.)
        add('material6',k,lo,hi,default,'appearance','material','appearance_requires_render',
            'corresponding nonzero rim/brow strength' if 'width' in k else None)
    for k,(lo,hi) in material7.REGISTRY.items():
        dependent=None if k.endswith('_strength') else ('socket_strength > 0' if k.startswith('socket') else 'lip_strength > 0')
        add('material7',k,lo,hi,MATERIAL7_DEFAULTS[k],'appearance','material','appearance_requires_render',dependent)
    for k,(lo,hi) in material8.REGISTRY.items():
        add('material8',k,lo,hi,0.,'appearance','material','appearance_requires_render')
    hist=list(m['historical_controls'])
    if any('local:'+k in out for k in hist):raise ValueError('Archived ID active')
    counts={s:sum(v['stage']==s for v in out.values()) for s in sorted({v['stage'] for v in out.values()})}
    return {'version':VERSION,'editable_sha256':digest(editable),'neutral_sha256':digest(neutral),
            'local_master_sha256':digest(master),'controls':out,'per_stage':counts,
            'archived_local_ids':hist,'active_count':len(out),
            'all_ranges_enumerable':True,'full_image_regression_connected':False,
            'physical_v8_aliases':schema['v8_neutral_binding'],
            'approved':False,'reference_images_used':False}

def partition(spec,profile):
    if not isinstance(profile,dict):raise ValueError('Expected ID/value mapping')
    result={}
    for k,value in profile.items():
        s=spec['controls'].get(k)
        if s is None:raise ValueError('Unknown/archived ID '+k)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not s['minimum']<=value<=s['maximum']:
            raise ValueError('Out of range '+k)
        result.setdefault(s['stage'],{})[s['native_id']]=value
    return result

def run(editable,neutral,master,profile_file,output,receipt):
    if Path(output).exists() or Path(receipt).exists():raise ValueError('Fresh paths required')
    spec=catalog(editable,neutral,master)
    p=json.loads(Path(profile_file).read_text())
    if set(p)!={'purpose','values'} or p['purpose']!='reference_independent_formative_test':
        raise ValueError('Only reference-independent formative profile permitted; image regression must use separately authorized coordinator')
    groups=partition(spec,p['values'])
    stages=['legacy','local','semantic','curves','material6','material7','material8']
    receipts={}
    with tempfile.TemporaryDirectory(prefix='v9_numeric_stages_',dir=str(Path(output).parent)) as tmp:
        path=Path(editable)
        for i,stage in enumerate(stages):
            if stage not in groups:continue
            values=groups[stage];dest=Path(tmp)/f'{i:02}_{stage}.glb'
            cfg=Path(tmp)/f'{i:02}_{stage}.json';r=Path(tmp)/f'{i:02}_{stage}_receipt.json'
            if stage=='legacy':
                cfg.write_text(json.dumps({'values':values}));apply_numeric.run(str(path),str(cfg),str(dest),str(r))
            elif stage=='local':
                cfg.write_text(json.dumps(values));local.apply(path,neutral,master,cfg,dest,r)
            elif stage=='semantic':
                cfg.write_text(json.dumps({'semantic':values}));semantic.run(path,cfg,dest,r)
            elif stage=='curves':
                cfg.write_text(json.dumps(values));curves.run(path,cfg,dest,r)
            elif stage=='material6':
                cfg.write_text(json.dumps(values));material6.run(path,cfg,dest,r)
            elif stage=='material7':
                cfg.write_text(json.dumps({**MATERIAL7_DEFAULTS,**values}));material7.run(path,cfg,dest,r)
            else:material8.run(path,values,dest,r)
            receipts[stage]={'input_values':values,'glb_sha256':digest(dest),'receipt':json.loads(r.read_text())}
            if path.parent==Path(tmp):path.unlink()
            path=dest
        shutil.copyfile(path,output)
    a=audit(output)
    if a['errors']:raise ValueError(str(a['errors']))
    result={'version':VERSION,'editable_sha256':spec['editable_sha256'],
        'master_sha256':spec['local_master_sha256'],'active_controls':spec['active_count'],
        'per_stage':spec['per_stage'],'executed_stages':list(receipts),'stages':receipts,
        'profile':p,'structural':a,'reference_images_used':False,'regression_started':False,'approved':False,
        'limitations':['one sampled profile is not proof of all combinations','image and automatic residual calibration not connected',
            'material/companion parameters require rendered effect checks']}
    Path(receipt).write_text(json.dumps(result,ensure_ascii=False,indent=2));return result

if __name__=='__main__':
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('catalog');r=sub.add_parser('run')
    for k in ('editable','neutral','master','output'):c.add_argument(k)
    for k in ('editable','neutral','master','profile_file','output','receipt'):r.add_argument(k)
    p=vars(a.parse_args());cmd=p.pop('cmd')
    if cmd=='catalog':
        out=p.pop('output')
        if Path(out).exists():raise ValueError('Fresh path required')
        s=catalog(**p);Path(out).write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')))
        print(json.dumps({'active_count':s['active_count'],'per_stage':s['per_stage'],'historical':len(s['archived_local_ids'])}))
    else:
        s=run(**p);print(json.dumps({'active_controls':s['active_controls'],'executed_stages':s['executed_stages'],'structural':s['structural']},ensure_ascii=False))
