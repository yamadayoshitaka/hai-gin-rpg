"""Actual-render numeric proposal, for self-generated formative GLB targets only.

A generic route exists for any registered numeric ID: fresh candidate GLB, fixed
camera, actual projection, part-focused residual, more/less correction proposal.
A runtime rejection, hidden/depth-ambiguous control and negligible observed
response are explicitly retained; not all routes have been exercised.
No portrait image input or original-image regression allocation.
"""
import argparse,json,subprocess,sys,math
from pathlib import Path
import numpy as np
from PIL import Image
from audit_anatomy_glb_v4 import glb
from complete_face_controls import digest
from compact_review_glb import compact
import formative_dispatch_v10 as dispatch

RENDERER=Path(__file__).resolve().parent.parent/'render_anatomical_review_v10.py'
def focus_for(key,spec):
    stage,native=key.split(':',1) if ':' in key else ('',key)
    if stage=='hair_section':return 'head'
    group=(native+' '+str(spec.get('group',''))).lower()
    if any(x in group for x in ('hairline','hair_','hair.','髪','scalp','temple')):return 'head'
    if any(x in group for x in ('brow','iris','eyeball','canthus','lash','lid','eye','眉','目','涙')):return 'eyes'
    if any(x in group for x in ('mouth','oral','tongue','tooth','lip','口','唇')):return 'mouth'
    if any(x in group for x in ('nose','cheek','chin','jaw','鼻','頬','顎','face','額','skin.')):return 'face'
    if any(x in group for x in ('head','ear','neck','輪郭','頭','耳','首','fringe')):return 'head'
    return 'body'
def render(glb_path,out,focus,views):
    out=Path(out);out.mkdir()
    small=out/'review.glb';compact(Path(glb_path),small,out/'compact.json')
    files=[]
    for angle in views:
        image=out/f'view_{angle:g}.png'
        cmd=['blender','-b','-t','3','-P',str(RENDERER),'--',str(small),str(image),'--focus',focus,
             '--yaw',str(angle),'--samples','16','--threads','3','--size','512']
        if focus in ('eyes','mouth','face'):cmd.append('--hide-hair')
        with (out/f'view_{angle:g}.log').open('w') as f:
            subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
        if not image.is_file():raise ValueError('Projection render failed')
        files.append(image)
    return files
def image_rmse(a,b):
    x=np.asarray(Image.open(a).convert('RGB'),np.float32)/255.
    y=np.asarray(Image.open(b).convert('RGB'),np.float32)/255.
    if x.shape!=y.shape:raise ValueError('Unequal cameras')
    # exact camera, no rescaling; central ROI eliminates head-crop padding.
    h,w=x.shape[:2];sl=np.s_[h//10:h-h//10,w//10:w-w//10]
    return float(np.sqrt(np.mean((x[sl]-y[sl])**2)))
def run(editable,neutral,master,profile,key,target,target_receipt,out,step=.10,focus=None):
    out=Path(out)
    if out.exists():raise ValueError('Fresh output directory required')
    q=json.loads(Path(target_receipt).read_text());d,_=glb(target)
    extras=d.get('extras',{})
    if q.get('output_sha256')!=digest(target) or not any(k.startswith('v10_') and v.get('reference_images_used') is False for k,v in extras.items() if isinstance(v,dict)):
        raise ValueError('Target is not a verified reference-independent formative GLB')
    if q.get('reference_images_used') is True or q.get('image_regression_started') is True:
        raise ValueError('A fitted target is prohibited')
    spec=dispatch.catalog(editable,neutral,master);p=json.loads(Path(profile).read_text())
    if set(p)!={'purpose','values'} or p['purpose']!='reference_independent_formative_test':raise ValueError('Profile purpose')
    dispatch.partition(p['values'],spec)
    s=spec['controls'][key];lo,hi=s['minimum'],s['maximum'];v=p['values'].get(key,s['default'])
    if not 0<step<=.5:raise ValueError('Step is fraction of registered range')
    f=focus or focus_for(key,s);obs=s.get('observation','unknown')
    angles=[0.,45.,90.] if ('depth' in str(obs) or f in ('head','body')) else [0.]
    out.mkdir()
    projected=render(target,out/'target',f,angles)
    trials=[];vals=sorted(set([max(lo,v-step*(hi-lo)),v,min(hi,v+step*(hi-lo))]))
    for k,value in enumerate(vals):
        path=out/f'candidate_{k}';path.mkdir()
        config={'purpose':p['purpose'],'values':{**p['values'],key:value}}
        cfg=path/'profile.json';cfg.write_text(json.dumps(config,indent=2))
        dest=path/'candidate.glb';receipt=path/'receipt.json'
        try:
            dispatch.run(editable,neutral,master,cfg,dest,receipt)
            imgs=render(dest,path/'projection',f,angles)
            residuals=[image_rmse(x,y) for x,y in zip(imgs,projected)]
            trials.append({'value':value,'residual_by_yaw':dict(zip(map(str,angles),residuals)),'mean_roi_rmse':float(np.mean(residuals)),
                           'candidate_sha256':digest(dest),'rendered':True})
        except (ValueError,AssertionError,subprocess.CalledProcessError) as ex:
            trials.append({'value':value,'rendered':False,'rejected':str(ex)[:1500]})
    ok=[i for i in trials if i['rendered']]
    baseline=next((i for i in ok if i['value']==v),None)
    best=min(ok,key=lambda i:i['mean_roi_rmse']) if ok else None
    # Observability is not inferred from name alone. A flat score or render
    # noise-scale difference does not justify an automatic inferred correction.
    delta=(baseline['mean_roi_rmse']-best['mean_roi_rmse']) if baseline and best else None
    result={'target_sha256':digest(target),'key':key,'focus':f,'views':angles,'observation':obs,'baseline_value':v,
        'proposed_value':best['value'] if delta is not None and delta>.0005 else None,
        'measured_residual_improvement':delta,'trials':trials,'target_kind':'self_generated_formative_glb',
        'reference_images_used':False,'image_regression_started':False,'approved':False,
        'limitations':['ROI RGB RMSE is a synthetic render residual, not human likeness','only requested key sampled','reference alignment, true occlusion/visibility per control, real image feature calibration and all-ID testing remain']}
    (out/'probe.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('editable','neutral','master','profile','key','target','target_receipt','out'):p.add_argument(k)
    p.add_argument('--step',type=float,default=.10);p.add_argument('--focus',choices=('head','face','eyes','mouth','hairline','body'))
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
