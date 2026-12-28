#!/usr/bin/env python3
"""Register QA-passed real GLBs under existing IDs, retaining temporary approval.
Run only after candidate GLBs have been copied into the repo at the specified path.
Does not mark photoreal approval. Atomic registry rewrite after all checks.
"""
import argparse, json, hashlib, os
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--registry',required=True)
    ap.add_argument('--report',required=True)
    ap.add_argument('--repo-root',required=True)
    ap.add_argument('--glb-prefix',default='dev2-modules/objects/map-tiles/temporary-glb')
    a=ap.parse_args()
    root=Path(a.repo_root).resolve()
    registry_path=Path(a.registry)
    data=json.loads(registry_path.read_text(encoding='utf-8'))
    rows={x['id']:x for x in data['items']}
    batch=json.loads(Path(a.report).read_text(encoding='utf-8'))
    updates=[]
    for result in batch['results']:
        if result['status']!='candidate_ready':continue
        id=result['assetId']
        if id not in rows or rows[id].get('categoryId')!='map_tile':raise ValueError('unregistered '+id)
        rel=Path(a.glb_prefix)/(id+'_CHATGPT_IMAGE_near.glb')
        full=(root/rel).resolve()
        if not full.is_relative_to(root) or not full.is_file() or full.stat().st_size<1024:
            raise ValueError('real GLB not committed '+str(rel))
        digest=hashlib.sha256(full.read_bytes()).hexdigest()
        if digest!=result['sha256']:raise ValueError('GLB sha256 mismatch '+id)
        updates.append((rows[id],rel.as_posix()))
    if not updates:raise ValueError('no validated candidate GLBs to register')
    for row,path in updates:
        row['candidateModel']=path
        row['surface']={**row.get('surface',{}),'repoPath':path}
        row['temporaryApproval']=True
        row['placementReady']=True
        row['photorealApproved']=False
        row['qualityReview']={**row.get('qualityReview',{}),'visualReviewRequired':True}
    tmp=registry_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    os.replace(tmp,registry_path)
    print(json.dumps({'registered':len(updates),'photorealApproved':False}))

if __name__=='__main__':main()
