#!/usr/bin/env python3
"""Build P1 terrain from ChatGPT-authored design specs and source images.
Usage:
 python3 chatgpt-tile-batch.py --registry ../registry.json --designs tile-designs.json --images /path/to/images --out /tmp/map-tile-build --blender blender
Only writes candidate GLBs and a registry PATCH PROPOSAL. Never changes registry or approves quality.
"""
import argparse, json, subprocess, hashlib
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--registry',required=True)
    ap.add_argument('--designs',required=True)
    ap.add_argument('--images',required=True)
    ap.add_argument('--out',required=True)
    ap.add_argument('--blender',default='blender')
    ap.add_argument('--only',nargs='*',default=[])
    a=ap.parse_args()
    root=Path(__file__).resolve().parent
    registry=json.loads(Path(a.registry).read_text(encoding='utf-8'))
    known={r['id']:r for r in registry['items']}
    designs=json.loads(Path(a.designs).read_text(encoding='utf-8'))
    if not isinstance(designs,list) or not designs:
        raise SystemExit('empty design list')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    results=[]
    for spec in designs:
        id=spec['assetId']
        if a.only and id not in a.only:
            continue
        if id not in known or known[id].get('categoryId')!='map_tile':
            results.append({'assetId':id,'status':'rejected','reason':'not registered map tile'});continue
        img_name=spec.get('imageFile',id+'.png')
        if Path(img_name).name!=img_name or Path(img_name).suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
            results.append({'assetId':id,'status':'rejected','reason':'unsafe image filename'});continue
        img=Path(a.images)/img_name
        if not img.is_file():
            results.append({'assetId':id,'status':'waiting_for_image','imageFile':img_name});continue
        spec_path=out/(id+'.spec.json')
        spec_path.write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        glb=out/(id+'.glb');report=out/(id+'.report.json')
        cmd=[a.blender,'-b','-t','2','--python',str(root/'chatgpt-design-blender.py'),'--',
             '--spec',str(spec_path),'--image',str(img),'--output',str(glb),'--report',str(report)]
        try:
            proc=subprocess.run(cmd,capture_output=True,text=True,timeout=900,check=False)
            if proc.returncode or not glb.exists() or not report.exists():
                results.append({'assetId':id,'status':'failed','error':(proc.stderr or proc.stdout)[-1800:]});continue
            qa=json.loads(report.read_text(encoding='utf-8'))
            if not qa.get('roundtrip') or qa.get('photorealApproved') is not False:
                results.append({'assetId':id,'status':'failed','error':'invalid quality report'});continue
            results.append({'assetId':id,'status':'candidate_ready','glb':str(glb),
                            'sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),
                            'registryAction':'manual review then replace existing ID; never auto-approve'})
        except (OSError,subprocess.TimeoutExpired) as e:
            results.append({'assetId':id,'status':'failed','error':str(e)})
    (out/'batch-report.json').write_text(json.dumps({'results':results,'registryModified':False,
           'approvalModified':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'total':len(results),'ready':sum(r['status']=='candidate_ready' for r in results),
                      'waiting':sum(r['status']=='waiting_for_image' for r in results)},ensure_ascii=False))
    if any(r['status']=='failed' for r in results):
        raise SystemExit(1)

if __name__=='__main__':
    main()
