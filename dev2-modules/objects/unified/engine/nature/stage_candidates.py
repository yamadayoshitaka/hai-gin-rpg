"""Verified output -> common object registry candidate registration.
No artistic approval, no placement, no fallback, no mutation of existing non-nature assets.
"""
import argparse, hashlib, json, shutil, struct
from pathlib import Path
from candidate_policy import candidate_decision
from extract_runtime_relief import extract

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def validate_ground_footprint(blob):
    size,kind=struct.unpack_from('<II',blob,12)
    assert kind==0x4E4F534A, 'GLB JSON chunk missing'
    data=json.loads(blob[20:20+size])
    meshes=[m for m in data['meshes'] if m.get('name','').startswith('PhotogrammetricRelief')]
    assert len(meshes)==1, 'one registered terrain base mesh required'
    positions=[data['accessors'][p['attributes']['POSITION']] for p in meshes[0]['primitives']]
    for axis in (0,2):
        assert abs(min(p['min'][axis] for p in positions)+2)<1e-5, 'terrain base minimum footprint'
        assert abs(max(p['max'][axis] for p in positions)-2)<1e-5, 'terrain base maximum footprint'
def validate(src,recipe):
    meta=json.loads((src/'candidate.json').read_text())
    assert meta['recipe']==recipe and meta['approved'] is False and meta['visualApproved'] is False
    assert meta['cyclesRendered'] is True
    source=meta['source']
    def authentic(data,asset):
        import re
        return (data.get('license')=='CC0-1.0' and data.get('asset')==asset and
                data.get('source')==f'https://ambientcg.com/get?file={asset}_1K-JPG.zip' and
                bool(re.fullmatch(r'[0-9a-f]{64}',str(data.get('archiveSha256','')))))
    assert authentic(source,recipe['source']), 'unverified source provenance/license; no substitute'
    extras=meta.get('additionalSources',{})
    assert set(extras)==set(recipe.get('additionalSources',[])), 'extra PBR source coverage'
    for asset,data in extras.items():
        assert authentic(data,asset), 'unverified additional PBR source'
    assert meta['source']['asset']==recipe['source']
    assert meta['validation']['errors']==meta['validation']['warnings']==0
    assert [m['level'] for m in meta['models']]==['near','mid','far']
    assert meta['models'][0]['triangles']>meta['models'][1]['triangles']>meta['models'][2]['triangles']>0
    assert meta['models'][0]['triangles']<=40000 and meta['models'][2]['triangles']<=4000
    for m in meta['models']:
        p=src/m['file'];b=p.read_bytes()
        assert len(b)==m['bytes'] and sha(p)==m['sha256']
        assert struct.unpack('<4sII',b[:12])==(b'glTF',2,len(b))
        if recipe['shape']=='ground':validate_ground_footprint(b)
        png=(src/(m['level']+'.png')).read_bytes()
        assert png[:8]==bytes.fromhex('89504e470d0a1a0a') and len(png)>5000
        jpg=(src/(m['level']+'.jpg')).read_bytes()
        assert jpg[:2]==bytes.fromhex('ffd8') and jpg[-2:]==bytes.fromhex('ffd9') and len(jpg)>5000
    views=('near','mid','far','near-opposite','near-detail')
    evidence=meta.get('reviewEvidence',{})
    assert set(evidence)==set(views), 'complete reimport review evidence required'
    for view in views:
        path=src/(view+'.png');jpg=src/(view+'.jpg')
        record=evidence[view]
        assert record['file']==path.name and record['sha256']==sha(path) and record['bytes']==path.stat().st_size
        with path.open('rb') as f:head=f.read(24)
        assert head[:8]==bytes.fromhex('89504e470d0a1a0a') and head[12:16]==b'IHDR'
        assert struct.unpack('>II',head[16:24])==(400,400), 'unexpected render dimensions'
        data=jpg.read_bytes()
        assert len(data)>5000 and data[:2]==bytes.fromhex('ffd8') and data[-2:]==bytes.fromhex('ffd9')
    if recipe['key']=='snowmountain':
        assert all(meta['materialEvidence'][lod]['exposedRockFaces']>0 for lod in ('near','mid','far'))
    if recipe['key']=='lava':
        assert all(meta['materialEvidence'][lod]['emission'] in ('original_cc0_emission','emission_derived_from_verified_source_color') for lod in ('near','mid','far'))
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
    # Extract the exact hash-bound runtime shape before writing any candidates.
    runtime_profiles={r['key']:extract(output/r['key']/'near.glb',32) for r,_ in rows if r['key']=='cobblestone'}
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
        for name in ['candidate.json',*(level+ext for level in ('near','mid','far') for ext in ('.glb','.png','.jpg')),*(view+ext for view in ('near-opposite','near-detail') for ext in ('.png','.jpg'))]:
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
             'reviewImages':{level:rel+'/'+level+'.jpg' for level in lods},'reviewDetailImages':{view:rel+'/'+view+'.jpg' for view in ('near-opposite','near-detail')},'viewerEnabled':True,
             'status':'candidate','approved':False,'active':False,'registrationReady':False,
             'visualReview':'pending','materialSource':meta['source']['source'],'materialLicense':meta['source']['license'],
             'collision':{'type':'none' if plant else 'static_obstacle' if prop else 'mesh','walkable':not (water or prop or key in ('lava','cliff'))},
             'dimensions':{'width':1 if plant else 4,'depth':1 if plant else 4,'height':3.6 if shape=='waterfall' else 1 if prop else .3}}
        if previous.get('reviewHistory'):
            row['reviewHistory']=previous['reviewHistory'][-5:]
        if previous.get('seamReviewHistory'):
            row['seamReviewHistory']=previous['seamReviewHistory'][-5:]
        if meta.get('surfaceRelief') is not None:row['surfaceRelief']=meta['surfaceRelief']
        if key in runtime_profiles:
            assert runtime_profiles[key]['sourceSha256']==row['candidateRevision']
            row['runtimeRelief']=runtime_profiles[key]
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
