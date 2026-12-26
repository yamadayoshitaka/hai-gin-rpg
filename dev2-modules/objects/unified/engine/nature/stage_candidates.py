"""Verified output -> common object registry candidate registration.
No artistic approval, no placement, no fallback, no mutation of existing non-nature assets.
"""
import argparse, hashlib, json, shutil, struct
from pathlib import Path
from candidate_policy import candidate_decision

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def validate(src,recipe):
    meta=json.loads((src/'candidate.json').read_text())
    assert meta['recipe']==recipe and meta['approved'] is False and meta['visualApproved'] is False
    assert meta['cyclesRendered'] is True
    source=meta['source']
    authentic=(source['license']=='CC0-1.0' and source.get('source','').startswith('https://ambientcg.com/'))
    original=(recipe['key']=='road' and source['asset']=='Ground039' and
              source['license']=='original-generated-by-project' and
              source.get('source')=='generated:SilverReign/compacted-earth-road-v2' and
              'NOT ambientCG photography' in source.get('provenance',''))
    assert authentic or original, 'unverified source provenance/license'
    assert meta['source']['asset']==recipe['source']
    assert meta['validation']['errors']==meta['validation']['warnings']==0
    assert [m['level'] for m in meta['models']]==['near','mid','far']
    assert meta['models'][0]['triangles']>meta['models'][1]['triangles']>meta['models'][2]['triangles']>0
    assert meta['models'][0]['triangles']<=40000 and meta['models'][2]['triangles']<=4000
    for m in meta['models']:
        p=src/m['file'];b=p.read_bytes()
        assert len(b)==m['bytes'] and sha(p)==m['sha256']
        assert struct.unpack('<4sII',b[:12])==(b'glTF',2,len(b))
        png=(src/(m['level']+'.png')).read_bytes()
        assert png[:8]==bytes.fromhex('89504e470d0a1a0a') and len(png)>5000
        jpg=(src/(m['level']+'.jpg')).read_bytes()
        assert jpg[:2]==bytes.fromhex('ffd8') and jpg[-2:]==bytes.fromhex('ffd9') and len(jpg)>5000
    return meta
def target_id(by_id,canonical):
    revision=canonical+'_REVISION'
    return revision if revision in by_id else canonical

def stage(output,root=ROOT,keys=None):
    recipes=json.loads((HERE/'recipes.json').read_text())['items']
    if keys is not None:
        assert len(set(keys))==len(keys) and set(keys)<={r['key'] for r in recipes},'unknown or duplicate recipe key'
        recipes=[r for r in recipes if r['key'] in keys]
    registry=root/'registry.json';data=json.loads(registry.read_text())
    # Validate ALL outputs before modifying any registry files.
    rows=[(r,validate(output/r['key'],r)) for r in recipes]
    by_id={r['id']:r for r in data['items']}
    if len(by_id)!=len(data['items']):raise ValueError('DUPLICATE_MASTER_ID')
    # Identical GLB output is not a new artistic revision. Keep its review cycle intact.
    # Compare against the near-LOD digest already recorded in the common master.
    changed=[]
    for recipe,meta in rows:
        canonical='NATURE_REBUILD_'+recipe['key'].upper()
        oid=target_id(by_id,canonical)
        prior=by_id.get(oid,{})
        if prior.get('candidateRevision')==meta['models'][0]['sha256']:
            print('UNCHANGED_CANDIDATE',oid,flush=True)
            continue
        # Apply the same decision at the actual write boundary, including
        # manual invocations. Pending, exhausted, approved and unknown rows stay intact.
        oid,decision=candidate_decision(by_id,recipe['key'])
        if decision!='ELIGIBLE':
            print('QUALITY_HOLD',oid,decision,flush=True)
            continue
        changed.append((recipe,meta))
    rows=changed
    if not rows:
        print("No eligible changed candidates; master unchanged")
        return
    # Preflight every revision cap BEFORE creating directories or copying GLBs.
    # A mixed batch with one exhausted key must leave all candidates untouched.
    for recipe,_ in rows:
        canonical='NATURE_REBUILD_'+recipe['key'].upper()
        protected=by_id.get(canonical,{}).get('status')=='approved'
        oid=target_id(by_id,canonical)
        previous_cycle=by_id.get(oid,{}).get('photorealRevisionCycle',0)
        assert isinstance(previous_cycle,int) and 0<=previous_cycle<=5, 'invalid prior quality revision count: '+oid
        assert previous_cycle<5, f'{oid}: five photoreal review attempts exhausted; retain rejected candidate and report causes'
    built=[]
    for recipe,meta in rows:
        key=recipe['key'];canonical='NATURE_REBUILD_'+key.upper()
        # Never overwrite a protected approved asset. Stage a separate, unapproved
        # revision candidate so its new GLB can be reviewed independently.
        protected=canonical in by_id and by_id[canonical].get('status')=='approved'
        oid=target_id(by_id,canonical)
        directory=root/'unified'/'engine'/'candidates'/oid
        directory.mkdir(parents=True,exist_ok=True)
        for name in ['candidate.json',*(level+ext for level in ('near','mid','far') for ext in ('.glb','.png','.jpg'))]:
            shutil.copyfile(output/key/name,directory/name)
        rel=directory.relative_to(root).as_posix()
        lods={m['level']:{'repoPath':'dev2-modules/objects/'+rel+'/'+m['file'],'sha256':m['sha256'],'triangles':m['triangles']} for m in meta['models']}
        shape=recipe['shape'];plant=shape in ('grass','shrub');prop=plant or shape=='boulder';water=shape in ('river','shallows','waterfall')
        previous=by_id.get(oid,{})
        previous_cycle=previous.get('photorealRevisionCycle',0)
        assert isinstance(previous_cycle,int) and 0<=previous_cycle<=5,'invalid prior quality revision count: '+oid
        # Five attempts are an evaluation budget, never automatic artistic approval.
        # Existing rejected attempts remain traceable; do not silently reset them.
        # Never silently overwrite the fifth rejected review with a sixth attempt.
        # A new attempt after the cap requires explicit design review, not a
        # workflow rerun that reuses the same revision ID.
        assert previous_cycle<5, f'{oid}: five photoreal review attempts exhausted; retain rejected candidate and report causes'
        cycle=previous_cycle+1
        row={'photorealRevisionCycle':cycle,'photorealRevisionLimit':5,
             'photorealRevisionState':'review_required' if cycle<5 else 'review_required_limit_reached',
             'qualityReview':{'geometry':False,'pbrMaterials':False,'seams':False,'mobilePerformance':False,
                              'evidence':None},
             'id':oid,'name':recipe['name']+'（再構築候補）','categoryId':'map_tile','domain':'map_tile',
             'assetType':'vegetation' if plant else 'natural_prop' if prop else 'terrain_surface',
             'placementRole':'natural_object' if prop else 'ground_surface',
             'generationRecipeKey':key,'candidateModel':rel+'/near.glb','candidateMetadata':rel+'/candidate.json',
             'candidateRevision':lods['near']['sha256'],'candidateLodModels':lods,
             'reviewImages':{level:rel+'/'+level+'.jpg' for level in lods},'viewerEnabled':True,
             'status':'candidate','approved':False,'active':False,'registrationReady':False,
             'visualReview':'pending','materialSource':meta['source']['source'],'materialLicense':meta['source']['license'],
             'collision':{'type':'none' if plant else 'static_obstacle' if prop else 'mesh','walkable':not (water or prop or key in ('lava','cliff'))},
             'dimensions':{'width':1 if plant else 4,'depth':1 if plant else 4,'height':3.6 if shape=='waterfall' else 1 if prop else .3}}
        if previous.get('reviewHistory'):
            row['reviewHistory']=previous['reviewHistory'][-5:]
        if meta.get('surfaceRelief') is not None:row['surfaceRelief']=meta['surfaceRelief']
        if water:
            row['materialCandidateRequirements']={'surfaceType':'water','materialName':'WaterOpticalSurface','transparent':True,
              'geometry':'vertical' if shape=='waterfall' else 'horizontal','flowDirection':'placement','flowSpeedMps':3 if shape=='waterfall' else 1.4,'runtimeEnabled':True}
        if previous.get('revisionOfRetiredId'):
            # Preserve the retired-original relationship and recipe deduplication
            # when replacing a previously rejected revision candidate.
            row['revisionOfRetiredId']=previous['revisionOfRetiredId']
            row.pop('generationRecipeKey',None)
        elif protected:
            row['revisesObjectId']=canonical
            row.pop('generationRecipeKey',None)
        by_id[oid]=row;built.append(oid)
    assert len(built)==len(rows) and len(by_id)==len(set(by_id))
    data['items']=list(by_id.values());write(registry,data)
    print('Registered',len(built),'UNAPPROVED objects; 2D placement remains disabled')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--keys',nargs='*');a=p.parse_args();stage(a.output,keys=a.keys)
