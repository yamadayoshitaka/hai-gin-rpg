#!/usr/bin/env python3
"""100 sequential REAL GLB -> render -> reference score -> bounded improvement."""
import argparse,copy,hashlib,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,ImageFilter
CONTROLS=[('shape',k,.03) for k in ('l-eye-scale','r-eye-scale','l-eye-height1','r-eye-height1','l-eye-height2','r-eye-height2','mouth-upperlip-volume','mouth-lowerlip-volume','mouth-scale-horiz','mouth-trans-down-up','nose-width1','chin-width','head-scale-horiz','head-scale-depth')]
CONTROLS = [('face_structure',side,key,step) for side in ('eye_L','eye_R') for key,step in [('upper_open',.06),('lower_open',.06),('width',.04),('outer_tilt',.01)]] + [('shape',key,.04) for key in ('nose-width1','mouth-upperlip-volume','mouth-lowerlip-volume','chin-width')] + CONTROLS
def score(ref,render):
    def prep(p):
        im=Image.open(p).convert('RGB');w,h=im.size
        im=ImageOps.fit(im.crop((int(w*.18),int(h*.12),int(w*.82),int(h*.83))),(256,256))
        return np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1)),dtype=np.float32)/255
    a,b=prep(ref),prep(render);scores=[]
    for y in range(0,256,32):
        for x in range(0,256,32):
            u,v=a[y:y+32,x:x+32],b[y:y+32,x:x+32]
            mu,mv=u.mean(),v.mean();vu,vv=u.var(),v.var();cov=((u-mu)*(v-mv)).mean()
            scores.append((2*mu*mv+.01**2)*(2*cov+.03**2)/((mu*mu+mv*mv+.01**2)*(vu+vv+.03**2)))
    return float(np.mean(scores))
def mutate(cfg,control,direction):
    node=cfg
    for key in control[:-2]:node=node[key]
    key,step=control[-2:];old=float(node[key])
    lo,hi=((-1.,1.) if control[0]=='shape' else ({'width':(.85,1.18),'upper_open':(.55,1.25),'lower_open':(.55,1.25),'outer_tilt':(-.10,.10)}[key] if control[0]=='face_structure' else ((-.010,.012) if key=='height' else (-.005,.012))))
    node[key]=round(max(lo,min(hi,old+direction*step)),6)
    return node[key]!=old
def main():
    ap=argparse.ArgumentParser()
    for k in ('root','assets','reference','preset','out'):ap.add_argument('--'+k,type=Path,required=True)
    ap.add_argument('--iterations',type=int,default=100);a=ap.parse_args()
    if not 1 <= a.iterations <= 100:raise ValueError('iterations must be between 1 and 100')
    for p in (a.reference,a.assets,a.preset,a.root/'generate_v4.py',a.root/'make_textures.py'):
        if not p.exists():raise FileNotFoundError(p)
    a.out.mkdir(parents=True,exist_ok=True)
    best=json.loads(a.preset.read_text());best_score=None;history=[]
    for i in range(a.iterations):
        d=a.out/('iteration_%03d'%(i+1));d.mkdir(exist_ok=True)
        trial=copy.deepcopy(best)
        if i:
            axis=CONTROLS[((i-1)//2)%len(CONTROLS)]
            mutate(trial,axis,1 if (i-1)%2==0 else -1)
        preset=d/'preset.json';preset.write_text(json.dumps(trial,indent=2))
        cmds=[[sys.executable,str(a.root/'make_textures.py'),'--assets',str(a.assets),'--preset',str(preset),'--out',str(d/'textures')],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'generate_v4.py'),'--','--assets',str(a.assets),'--preset',str(preset),'--textures',str(d/'textures'),'--out',str(d),'--lod','0','--morph-set','none','--render'],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'qa_v4.py'),'--',str(d/'mannequin_v4_lod0.glb'),str(d/'roundtrip.json')]]
        try:
            with (d/'process.log').open('w') as log:
                for cmd in cmds:subprocess.run(cmd,cwd=a.root,stdout=log,stderr=subprocess.STDOUT,check=True)
            glb=d/'mannequin_v4_lod0.glb';front=d/'face_front.png'
            if not glb.is_file() or not front.is_file():raise FileNotFoundError('actual GLB or frontal render')
            value=score(a.reference,front);improved=best_score is None or value>best_score
            if improved:
                best_score=value;best=trial
                shutil.copy2(glb,a.out/'best.glb');shutil.copy2(front,a.out/'best_front.png')
            record={'iteration':i+1,'score_proxy':value,'best':best_score,'improved':improved,'glb_sha256':hashlib.sha256(glb.read_bytes()).hexdigest()}
        except Exception as exc:
            record={'iteration':i+1,'failed':str(exc)}
            history.append(record);(a.out/'progress.json').write_text(json.dumps(history,indent=2))
            raise
        history.append(record);(a.out/'progress.json').write_text(json.dumps(history,indent=2))
        (a.out/'best_preset.json').write_text(json.dumps(best,indent=2))
    # Visual overlay is a review aid, never an approval decision.
    reference=ImageOps.fit(Image.open(a.reference).convert('RGB'),(768,768))
    rendered=ImageOps.fit(Image.open(a.out/'best_front.png').convert('RGB'),(768,768))
    Image.blend(reference,rendered,.5).save(a.out/'best_overlay_50.png')
    panel=Image.new('RGB',(1536,768));panel.paste(reference,(0,0));panel.paste(rendered,(768,0));panel.save(a.out/'reference_vs_best_front.png')
    (a.out/'summary.json').write_text(json.dumps({'completed':len(history),'best_proxy':best_score,'approved':False,'limitations':'Image SSIM proxy; human facial likeness review required'},indent=2))
if __name__=='__main__':main()
