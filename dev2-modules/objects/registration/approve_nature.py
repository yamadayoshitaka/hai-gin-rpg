"""Explicit visual approval of a single exact revision of every selected nature object.
This is not a generator, automatic approval, or a candidate runtime fallback.
"""
import argparse, hashlib, json, re, shutil, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'unified/engine/nature'))
from stage_candidates import validate
CRITERIA=('geometry','material','lighting','seams','lod','collision','performance')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(root,rel):
    if not isinstance(rel,str):raise ValueError('missing registered path')
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError('invalid registered path: '+rel)
    return p
def approve(root,requests,actor):
    if not actor or not isinstance(requests,list) or not requests:raise ValueError('explicit review required')
    reg=root/'registry.json';data=json.loads(reg.read_text())
    byid={x['id']:x for x in data['items']}
    if len(byid)!=len(data['items']):raise ValueError('duplicate registered IDs')
    recipes={x['key']:x for x in json.loads((root/'unified/engine/nature/recipes.json').read_text())['items']}
    selected=set();plans=[]
    for q in requests:
        x=byid[q['objectId']]
        if x['id'] in selected:raise ValueError('duplicate decision')
        selected.add(x['id'])
        if x.get('status')!='candidate' or x.get('active') is not False or x.get('approved') is not False or not x.get('generationRecipeKey'):raise ValueError('not an unapproved nature candidate')
        if q.get('decision')!='approve' or q.get('revisionId')!=x['candidateRevision']:raise ValueError('stale or missing decision')
        if not isinstance(q.get('evidence'),str) or not q['evidence'].strip():raise ValueError('review observations required')
        if set(q.get('checks',{}))!=set(CRITERIA) or not all(q['checks'][k] is True for k in CRITERIA):raise ValueError('all visual and runtime acceptance criteria must be explicitly confirmed')
        m=safe(root,x['candidateMetadata']);meta=validate(m.parent,recipes[x['generationRecipeKey']])
        image_hashes={}
        for model in meta['models']:
            level=model['level'];row=x['candidateLodModels'][level];src=safe(root,row['repoPath'].removeprefix('dev2-modules/objects/'))
            if sha(src)!=model['sha256'] or row['sha256']!=model['sha256']:raise ValueError('model revision mismatch')
            image=safe(root,x['reviewImages'][level]);image_hashes[level]=sha(image)
        if image_hashes!=q.get('reviewImageSha256'):raise ValueError('review image hashes differ from reviewed evidence')
        plans.append((x,meta,q,image_hashes))
    # Only after all requests validate, create actual approved runtime payloads from verified GLB bytes.
    for x,meta,q,image_hashes in plans:
        approved={}
        for model in meta['models']:
            level=model['level'];src=safe(root,x['candidateLodModels'][level]['repoPath'].removeprefix('dev2-modules/objects/'))
            target=root/'generated'/x['id']/('approved-'+level+'.glb')
            if not re.fullmatch(r'[A-Za-z0-9_-]+',x['id']):raise ValueError('unsafe ID')
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists() and sha(target)!=model['sha256']:raise ValueError('approved path occupied by different bytes')
            shutil.copyfile(src,target)
            approved[level]={**x['candidateLodModels'][level],'repoPath':'dev2-modules/objects/'+target.relative_to(root).as_posix()}
        near=approved['near']
        x.update(status='approved',approved=True,active=True,registrationReady=True,activeRevision=x['candidateRevision'],
                 activeModel=near['repoPath'].removeprefix('dev2-modules/objects/'),activeModelSha256=near['sha256'],surface={'repoPath':near['repoPath']},
                 lodModels=approved,visualReview='accepted',visualEvidence={'actor':actor,'revisionId':x['candidateRevision'],'observations':q['evidence'],'checks':q['checks'],'reviewImageSha256':image_hashes})
    with tempfile.NamedTemporaryFile('w',dir=root,delete=False,encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');tmp=Path(f.name)
    tmp.replace(reg)
    print('Explicit nature approvals applied:',len(plans))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('--actor',required=True);p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args();approve(a.root,json.loads(a.request.read_text()),a.actor)
