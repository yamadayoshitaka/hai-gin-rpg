"""Stage only the exact reviewed wasteland rejected candidate into isolated research registry."""
import json,hashlib,sys
from pathlib import Path
import stage_candidates
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read(HERE/'held-wasteland-reviewed.json')
assert manifest['runId']==52045048944 and len(manifest['items'])==1 and manifest['items'][0]['key']=='wasteland' and manifest['items'][0]['attemptCycle']==5
source=Path(sys.argv[1]);work=Path(sys.argv[2]);work.mkdir(exist_ok=True)
rpath=ROOT/'registry.json';data=read(rpath);rows={r['id']:r for r in data['items']}
lockpath=ROOT/'map-studio/frozen-research-originals.json';lock=read(lockpath)
locked_ids={r['id'] for r in lock['items']}
keys=[]
for item in manifest['items']:
    key=item['key'];oid=item['id'];assert oid not in locked_ids
    prior=rows[oid];assert prior['candidateRevision']==item['previousRevision'] and prior['photorealRevisionCycle']==item['previousCycle']
    assert prior['approved'] is False and prior['status']=='candidate' and prior['visualReview']=='rejected' and prior.get('generationHoldReason')
    assert item['attemptCycle']==item['previousCycle']+1<=5 and item['result']=='rejected'
    folder=source/('dev2-held-redesign-'+key);attempt=read(folder/'attempt.json')
    assert attempt['candidateRevision']==item['candidateRevision'] and attempt['technicalValidation']=='PASS' and attempt['sourceCommit']==manifest['sourceCommit']
    mp=folder/key;meta=read(mp/'candidate.json');assert meta['models']==item['lods']
    for view,ev in item['images'].items():
        assert sha(mp/(view+'.png'))==ev['pngSha256'] and sha(mp/(view+'.jpg'))==ev['jpgSha256']
    # Preserve original rows in Git history; source-qualified rejected candidate stage consumes its exact cycle.
    (work/key).symlink_to(mp.resolve(),target_is_directory=True);keys.append(key)
    del prior['generationHoldReason']
# stage's built-in validation and eligibility checks apply to the exact reviewed input recipe.
rpath.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
recipes=HERE/'recipes.json';original=recipes.read_bytes()
try:
    recipes.write_bytes((HERE/'held-redesign-recipes.json').read_bytes())
    stage_candidates.stage(work,root=ROOT,keys=keys)
finally:
    recipes.write_bytes(original)
data=read(rpath);rows={r['id']:r for r in data['items']}
for item in manifest['items']:
    r=rows[item['id']]
    assert r['candidateRevision']==item['candidateRevision'] and r['photorealRevisionCycle']==item['attemptCycle']
    assert r['approved'] is False and r['active'] is False
    ev={'cycle':item['attemptCycle'],'candidateRevision':item['candidateRevision'],'result':'rejected','date':'2026-12-27','reviewer':'ChatGPT','sourceCommit':manifest['sourceCommit'],'runId':manifest['runId'],'viewKind':'three_lod_plus_opposite_detail','reason':item['reason'],'nextChange':'回帰上限到達・再生成禁止' if item['attemptCycle']==5 else '固体氷の適切な写真測量出典と厚み・亀裂の再設計まで保留','images':{v:{'path':r['candidateModel'].rsplit('/',1)[0]+'/'+v+'.jpg','sha256':x['jpgSha256']} for v,x in item['images'].items()}}
    r.setdefault('reviewHistory',[]).append(ev);r['visualReview']='rejected';r['photorealRevisionState']='rejected_limit_reached' if item['attemptCycle']==5 else 'rejected_reviewed'
    r['generationHoldReason']=ev['nextChange']
    if item['attemptCycle']==5:
        lock['items'].append({'id':r['id'],'cycle':5,'revision':r['candidateRevision'],'lods':r['candidateLodModels'],'reviewHistory':r['reviewHistory'],'seamReviewHistory':r.get('seamReviewHistory',[])})
write(rpath,data);write(lockpath,lock)
print('Reviewed rejected candidates:',len(keys),'frozen total:',len(lock['items']))
