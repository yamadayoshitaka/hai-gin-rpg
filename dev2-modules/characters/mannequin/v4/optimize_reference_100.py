#!/usr/bin/env python3
"""100 sequential REAL GLB -> render -> reference score -> bounded improvement."""
import argparse,copy,hashlib,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,ImageFilter
from landmarks_v4 import detect, compare, overlay
CONTROLS=[('shape',k,.03) for k in ('l-eye-scale','r-eye-scale','l-eye-height1','r-eye-height1','l-eye-height2','r-eye-height2','mouth-upperlip-volume','mouth-lowerlip-volume','mouth-scale-horiz','mouth-trans-down-up','nose-width1','chin-width','head-scale-horiz','head-scale-depth')]
CONTROLS += [('hair','flow',key,step) for key,step in [('part',.035),('density',.08),('length',.06),('strand_radius',.00003),('sweep',.05),('volume',.05)]] + [('hair','sections',section,key,step) for section in ('bang_center','bang_left','bang_right','temple_left','temple_right','side_left','side_right','back_upper','back_middle','back_lower') for key,step in [('width',.05)]] + [('brows',side,key,step) for side in ('L','R') for key,step in [('height',.0005),('arch',.0004),('width',.002),('peak',.025)]]
CONTROLS = [('face_structure',side,key,step) for side in ('eye_L','eye_R') for key,step in [('upper_open',.06),('lower_open',.06),('width',.04),('outer_tilt',.01)]] + [('shape',key,.04) for key in ('nose-width1','mouth-upperlip-volume','mouth-lowerlip-volume','chin-width')] + CONTROLS
def aligned_pair(ref,render):
    """Face-region normalization; explicitly NOT a facial-landmark detector.
    Use the same fixed facial region for both images to avoid comparing
    background or hairstyle as though it were facial geometry.
    """
    def prep(path):
        im=Image.open(path).convert('RGB')
        w,h=im.size
        return ImageOps.fit(im.crop((int(w*.27),int(h*.18),int(w*.73),int(h*.75))),(256,256))
    return prep(ref),prep(render)

def geometry_proxy(ref,render):
    # Edge-map discrepancy is a separate coarse geometric signal; not
    # landmark correspondence or proof of facial identity.
    a,b=aligned_pair(ref,render)
    def edges(im):
        x=np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2)),dtype=np.float32)/255
        gy,gx=np.gradient(x)
        e=np.hypot(gx,gy)
        return e/(e.max()+1e-6)
    a,b=edges(a),edges(b)
    return float(1.-np.mean(np.abs(a-b)))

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
    for part in control[:-2]:
        if not isinstance(node,dict) or part not in node:
            return False
        node=node[part]
    key,step=control[-2:]
    if not isinstance(node,dict) or key not in node: return False
    old=float(node[key])
    if not np.isfinite(old):raise ValueError('Nonfinite optimization control')
    if control[0]=='shape':
        lo,hi=-1.,1.
    elif control[0]=='face_structure':
        lo,hi={'width':(.85,1.18),'upper_open':(.55,1.25),'lower_open':(.55,1.25),'outer_tilt':(-.10,.10)}[key]
    else:
        lo,hi=-1.,1.
    if control[0]=='hair':
        lo,hi = ((.00015,.0012) if key=='strand_radius' else ((0.,1.) if key=='part' else (.05,2.5)))
    elif control[0]=='brows':
        lo,hi = ((.3,.75) if key=='peak' else ((-.010,.012) if key=='height' else ((-.005,.012) if key=='arch' else ((.025,.070) if key=='width' else (.001,.10)))))
    node[key]=round(max(lo,min(hi,old+direction*step)),6)
    return node[key]!=old
def main():
    ap=argparse.ArgumentParser()
    for k in ('root','assets','reference','preset','out'):ap.add_argument('--'+k,type=Path,required=True)
    ap.add_argument('--iterations',type=int,default=100)
    ap.add_argument('--photo-mapping',type=Path,help='Verified portrait-to-UV correspondence JSON; enables real photo skin bake')
    a=ap.parse_args()
    if a.photo_mapping is not None and not a.photo_mapping.is_file():
        raise FileNotFoundError(a.photo_mapping)
    if not 1 <= a.iterations <= 100:raise ValueError('iterations must be between 1 and 100')
    for p in (a.reference,a.assets,a.preset,a.root/'generate_v4.py',a.root/'make_textures.py'):
        if not p.exists():raise FileNotFoundError(p)
    a.out.mkdir(parents=True,exist_ok=True)
    best=json.loads(a.preset.read_text());best_score=None;history=[]
    # Keep a stable starting point: an unsuccessful direction must not consume
    # another full GLB build when its value is already clamped.
    visited=set()
    reference_points=detect(a.reference)
    # Ten trials span independent facial regions before refining one axis twice.
    priority=[('shape','nose-width1',.04),('shape','mouth-scale-horiz',.03),
              ('shape','mouth-upperlip-volume',.04),('shape','chin-width',.04),
              ('face_structure','eye_L','upper_open',.06),
              ('face_structure','eye_R','upper_open',.06),
              ('brows','L','height',.0005),('hair','flow','part',.035),
              ('hair','flow','volume',.05)]
    for i in range(a.iterations):
        d=a.out/('iteration_%03d'%(i+1));d.mkdir(exist_ok=True)
        trial=copy.deepcopy(best)
        axis=None
        if i:
            # Deterministic fallback avoids a full GLB render of an already
            # visited candidate, including when a control is saturated.
            axes=[priority[i-1]] if i-1<len(priority) else []
            axes += [CONTROLS[(i-1+j)%len(CONTROLS)] for j in range(len(CONTROLS))]
            found=False
            for axis in axes:
                for direction in (1 if (i-1)%2==0 else -1,
                                  -1 if (i-1)%2==0 else 1):
                    candidate=copy.deepcopy(best)
                    if not mutate(candidate,axis,direction):continue
                    fingerprint=json.dumps(candidate,sort_keys=True)
                    if fingerprint in visited:continue
                    trial=candidate;found=True;break
                if found:break
            if not found:raise ValueError('No distinct bounded optimization candidate')
        fingerprint=json.dumps(trial,sort_keys=True)
        if fingerprint in visited:raise ValueError('Duplicate baseline candidate')
        visited.add(fingerprint)
        preset=d/'preset.json';preset.write_text(json.dumps(trial,indent=2))
        texture_cmd=[sys.executable,str(a.root/'make_textures.py'),'--assets',str(a.assets),'--preset',str(preset),'--out',str(d/'textures')]
        if a.photo_mapping is not None:
            texture_cmd += ['--photo',str(a.reference),'--photo-mapping',str(a.photo_mapping)]
        cmds=[texture_cmd,
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'generate_v4.py'),'--','--assets',str(a.assets),'--preset',str(preset),'--textures',str(d/'textures'),'--out',str(d),'--lod','0','--morph-set','none','--render'],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'qa_v4.py'),'--',str(d/'mannequin_v4_lod0.glb'),str(d/'roundtrip.json')],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'audit_skin_glb_v4.py'),'--',str(d/'mannequin_v4_lod0.glb'),str(d/'skin_glb_audit.json')],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'render_front_glb.py'),'--',str(d/'mannequin_v4_lod0.glb'),str(d/'face_front_glb.png')],
              ['blender','-b','-t','4','--python-exit-code','1','-P',str(a.root/'render_front_glb.py'),'--',str(d/'mannequin_v4_lod0.glb'),str(d/'face_front_no_hair.png'),'--hide-hair']]
        try:
            with (d/'process.log').open('w') as log:
                for cmd in cmds:subprocess.run(cmd,cwd=a.root,stdout=log,stderr=subprocess.STDOUT,check=True)
            if a.photo_mapping is not None:
                bake_report=d/'textures'/'skin_photo_bake_report.json'
                bake_mask=d/'textures'/'skin_photo_coverage.png'
                if not bake_report.is_file() or not bake_mask.is_file():
                    raise FileNotFoundError('Photo UV bake report or coverage mask')
                bake_info=json.loads(bake_report.read_text())
                if not 0 < bake_info.get('coverage_fraction',0) <= 1:
                    raise ValueError('Empty or invalid photo UV bake coverage')
            glb=d/'mannequin_v4_lod0.glb';front=d/'face_front_glb.png'
            if not glb.is_file() or glb.stat().st_size==0 or not front.is_file() or front.stat().st_size==0:
                raise FileNotFoundError('actual nonempty GLB or frontal render')
            points=detect(front)
            metrics=compare(reference_points,points)
            (d/'landmark_metrics.json').write_text(json.dumps(metrics,indent=2))
            overlay(a.reference,front,reference_points,metrics,d/'landmarks_overlay.png')
            photometric=score(a.reference,front);geometric=geometry_proxy(a.reference,front)
            # Hair-on/off paired renders isolate occlusion as a possible cause
            # of black cheek patches; this is diagnostic, not automatic approval.
            from cheek_diagnostics_v4 import diagnose
            from hair_diagnostics_v4 import analyze,save_difference_mask
            cheek=diagnose(front,d/'face_front_no_hair.png',points)
            (d/'cheek_diagnostics.json').write_text(json.dumps(cheek,indent=2))
            hair_metrics=analyze(front,d/'face_front_no_hair.png',points)
            (d/'hair_diagnostics.json').write_text(json.dumps(hair_metrics,indent=2))
            save_difference_mask(front,d/'face_front_no_hair.png',points,d/'hair_difference_mask.png')
            # Landmark accuracy is primary. A failed detector aborts the iteration.
            # A common objective for ALL trials avoids giving hair candidates
            # an artificial score bonus. Image terms are coarse proxies only.
            from candidate_evidence_v4 import collect
            evidence=collect(d)
            if evidence['missing']:raise ValueError('Incomplete GLB QA evidence: '+str(evidence['missing']))
            (d/'candidate_evidence.json').write_text(json.dumps(evidence,indent=2))
            hair_trial = bool(axis is not None and axis[0]=='hair')
            value=-(metrics['landmark_mean'] + .2*metrics['groups']['contour'])
            value += .025*photometric + .015*geometric
            improved=best_score is None or value>best_score
            if improved:
                best_score=value;best=trial
                shutil.copy2(glb,a.out/'best.glb');shutil.copy2(front,a.out/'best_front.png')
                shutil.copy2(d/'landmarks_overlay.png',a.out/'best_landmarks_overlay.png')
                shutil.copy2(d/'face_front_no_hair.png',a.out/'best_front_no_hair.png')
                shutil.copy2(d/'cheek_diagnostics.json',a.out/'best_cheek_diagnostics.json')
                shutil.copy2(d/'hair_diagnostics.json',a.out/'best_hair_diagnostics.json')
                shutil.copy2(d/'hair_difference_mask.png',a.out/'best_hair_difference_mask.png')
                shutil.copy2(d/'skin_glb_audit.json',a.out/'best_skin_glb_audit.json')
                (a.out/'best_landmark_metrics.json').write_text(json.dumps(metrics,indent=2))
            record={'iteration':i+1,'score_proxy':value,'photometric_proxy':photometric,'landmark_error':metrics['landmark_mean'],'control':str(axis) if i else 'baseline','cheek_diagnostics':cheek,'hair_diagnostics':hair_metrics,'hair_proxy_tiebreak':hair_trial,'region_errors':metrics['groups'],'edge_geometry_proxy':geometric,'best':best_score,'improved':improved,'glb_sha256':hashlib.sha256(glb.read_bytes()).hexdigest()}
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
    ref_face,render_face=aligned_pair(a.reference,a.out/'best_front.png')
    Image.blend(ref_face,render_face,.5).save(a.out/'face_region_overlay_50.png')
    panel=Image.new('RGB',(1536,768));panel.paste(reference,(0,0));panel.paste(rendered,(768,0));panel.save(a.out/'reference_vs_best_front.png')
    (a.out/'summary.json').write_text(json.dumps({'completed':len(history),'best_proxy':best_score,'approved':False,'photo_bake_enabled':bool(a.photo_mapping),'limitations':'Landmark alignment is 2D similarity only; photo bake requires verified UV mapping, camera calibration and manual realism approval remain outstanding'},indent=2))
if __name__=='__main__':main()
