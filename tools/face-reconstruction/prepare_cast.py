"""P72: source-verified, per-character image intake. Does NOT export a character GLB."""
import argparse, hashlib, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
IDS=('commander-male','garan')
VIEWS=('front','side','back','oblique')
W,H=1408,1056

def load_refs(repo, traces=None):
    if traces: return json.loads(traces.read_text(encoding='utf8'))
    module=(repo/'src/face-reference-p19.mjs').resolve().as_uri()
    code='import {P19_REFERENCES} from '+json.dumps(module)+'; console.log(JSON.stringify(P19_REFERENCES));'
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True))

def prepare(ref, source, output, allow_reencoded=False):
    if not source.is_file(): raise FileNotFoundError(source)
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    verified=digest==ref['sha256']
    if not verified and not allow_reencoded: raise ValueError(f'{source.name}: SHA256 mismatch. Do not reuse another character image.')
    with Image.open(source) as im:
        if abs(im.width/im.height-W/H)>.035: raise ValueError('Reference sheet aspect ratio is not 4:3')
        original_size=list(im.size); rgb=im.convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
    output.mkdir(parents=True,exist_ok=True)
    manifest={'source':source.name,'sha256':digest,'expected_sha256':ref['sha256'],'source_verified':verified,'original_size':original_size,'reference_size':[W,H],'views':{},'releaseApproved':False,'status':'intake-only'}
    for i,name in enumerate(VIEWS):
        v=ref['views'][name]; xs=[p[0] for p in v['points'].values()]+[p[0] for key in ('hair','beard') for poly in v[key] for p in poly]; x0=max(0,min(i*352,min(xs)-8)); x1=min(W,max((i+1)*352,max(xs)+8)); box=(x0,0,x1,H); crop=rgb.crop(box); crop.save(output/f'{name}.png')
        m={'crop':list(box),'center':[v['center'][0]-x0,v['center'][1]],'points':{k:[x-x0,y] for k,(x,y) in v['points'].items()}}
        for key in ('hair','beard'):
            mask=Image.new('L',((x1-x0)*3,H*3)); draw=ImageDraw.Draw(mask)
            for poly in v[key]:draw.polygon([(3*(x-x0),3*y) for x,y in poly],fill=255)
            if key=='beard' and name=='front' and len(v[key])>1:
                draw.polygon([(3*(x-x0),3*y) for x,y in v[key][1]],fill=0)
            mask.save(output/f'{name}_{key}_3x.png');m[key+'_polygons']=len(v[key])
        manifest['views'][name]=m
    p=ref['views']['front']['points']
    for label,keys,pad in [('eyes',('outerL','outerR','browL','browR','eyeL','eyeR'),18),('lips',('cornerL','cornerR','upperLip','lowerLip'),18)]:
        pts=[p[k] for k in keys];xs,ys=zip(*pts);box=(max(0,min(xs)-pad),max(0,min(ys)-pad),min(W,max(xs)+pad),min(H,max(ys)+pad));rgb.crop(box).save(output/f'{label}.png');manifest[label+'_crop']=list(box)
    (output/'intake.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    return manifest

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--traces',type=Path);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--character',choices=(*IDS,'all'),default='all');p.add_argument('--allow-reencoded',action='store_true');a=p.parse_args()
    refs=load_refs(a.repo,a.traces);ids=IDS if a.character=='all' else (a.character,);a.output.mkdir(parents=True,exist_ok=True)
    results={}; seen=set()
    for cid in ids:
        try:
            ref=refs[cid]; src=a.inputs/ref['file']; digest=hashlib.sha256(src.read_bytes()).hexdigest()
            if digest in seen:raise ValueError('Same source used for two characters')
            seen.add(digest);m=prepare(ref,src,a.output/cid,a.allow_reencoded);results[cid]={'status':'intake-ready','source_verified':m['source_verified']}
        except (OSError,ValueError,KeyError) as e:results[cid]={'status':'blocked','error':str(e)}
    (a.output/'batch_status.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(results,ensure_ascii=False,indent=2))
    return 0 if all(x['status']=='intake-ready' for x in results.values()) else 2
if __name__=='__main__':raise SystemExit(main())
