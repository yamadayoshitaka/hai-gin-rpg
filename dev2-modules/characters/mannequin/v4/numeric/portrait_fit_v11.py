"""Bounded visible-front, part-level character fitting with preserved V10 base.
Input: a fixed-camera diagnostic target JSON; no source-image shape reconstruction.
A fresh numerical profile is evaluated from the same protected source every time.
Each actual exported GLB is reloaded and measured; rejected attempts retained.
"""
import argparse,hashlib,json,math,subprocess,time,copy
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
from scipy.ndimage import binary_closing
from PIL import Image,ImageDraw
from portrait_projection_v11 import Projector,polygon,iou,mask_stats
from portrait_projection_v11 import LIB
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack,directions
from audit_glb import audit
from audit_anatomy_glb_v4 import glb
import portrait_eyes_lips_v11 as eye
import portrait_nose_brows_v11 as nb
import portrait_hair_v11 as hair

MODULES=(('eye_lip',eye),('nose_brow',nb),('hair',hair))
def registry():
    d={}
    for stage,mod in MODULES:
        for k,r in mod.REGISTRY.items():
            lo=r.get('minimum',r.get('min'));hi=r.get('maximum',r.get('max'))
            d[k]={**r,'stage':stage,'minimum':lo,'maximum':hi,'default':r.get('default',0.)}
    return d
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False))
def ellipse(n,c):
    x,y,r,s=c;th=np.linspace(0,2*np.pi,96,endpoint=False)
    return polygon(n,np.c_[x+r*np.cos(th),y+s*np.sin(th)])
def rows(m,axis=0,count=7):
    if axis==1:m=m.T
    y,x=np.where(m)
    if len(x)<5:return np.full(2+2*count,-100.)
    lo,hi=int(x.min()),int(x.max())
    ats=np.linspace(lo+.12*(hi-lo),hi-.12*(hi-lo),count)
    arr=[]
    for c in ats:
        q=np.where(m[:,max(lo,int(c)-1):min(hi+1,int(c)+2)].any(1))[0]
        arr.append((float(q.min()+.5),float(q.max()+.5)) if len(q) else (float(y.mean()),float(y.mean())))
    return np.r_[lo+.5,hi+.5,np.array(arr).ravel()]
def fixed_rows(m,ys):
    arr=[]
    for y in ys:
        x=np.where(m[max(0,y-2):y+3].any(0))[0]
        arr.append((float(x.min()+.5),float(x.max()+.5)) if len(x) else (384.,384.))
    return np.array(arr).ravel()
def meanerr(a,b):return float(np.linalg.norm(a-b,axis=1).mean())
class Fit:
    def __init__(self,source,target):
        self.source=Path(source);self.tgt=json.loads(Path(target).read_text());self.p=Projector(source,self.tgt['camera_size'])
        self.N=self.p.size;self.R=registry();self.names=self.p.names;self.buf=self.p.raster()
        A=np.array(self.tgt['baseline_alignment']['matrix']);T=np.array(self.tgt['baseline_alignment']['translation']);self.inv=np.linalg.inv(A)
        self.map=lambda p:(np.asarray(p)-T)@self.inv.T
        self.ref={k:self.map(v) for k,v in self.tgt['reference_points'].items()}
        self.b0={k:np.asarray(v,float) for k,v in self.tgt['manual_baseline_points'].items()}
        self.target_masks={}
        for sid,eye_key in (('R','left_eye'),('L','right_eye')):
            mask=polygon(self.N,self.ref[eye_key]);self.target_masks['eye_'+sid]=mask
            for tag in ('pupil','iris'):
                x,y,rx,ry=self.tgt['visible_'+tag+'_ellipses']['left' if sid=='R' else 'right']
                c=self.map([[x,y]])[0];scale=np.linalg.norm(self.inv[:,0])
                self.target_masks[tag+'_'+sid]=ellipse(self.N,[c[0],c[1],rx*scale,ry*scale])&mask
        self.target_masks['brow_L']=polygon(self.N,self.ref['right_brow'])
        self.target_masks['lips']=polygon(self.N,self.ref['lips'])
        self.roi=polygon(self.N,self.map([[250,140],[590,140],[590,260],[250,260]]))
        self.target_masks['forehead']=polygon(self.N,self.ref['forehead'])&self.roi
        self.hair_rows=np.linspace(self.map([[400,145]])[0,1],self.map([[400,255]])[0,1],7).astype(int)
        body=self.p.raster(select=['ContinuousBody'])
        self.bindings={k:[self.p.bind(x,'ContinuousBody',body) for x in self.b0[k]] for k in ('lips','nose','mouth_seam')}
        self.base=self.measure(self.p.old,self.p)
        self.target_feat=self.features(self.target_masks,self.ref)
        self.profile={k:float(r['default']) for k,r in self.R.items()}
        self.fields_cache={}
    def values(self,x):return {k:float(v) for k,v in zip(self.keys,x)}
    def deltas(self,profile):
        dest={}
        for stage,mod in MODULES:
            vals={k:float(profile.get(k,self.R[k]['default'])) for k in mod.REGISTRY}
            if not any(abs(vals[k]-self.R[k]['default'])>1e-12 for k in vals):continue
            q=mod.fields(self.p.old,self.p.t,vals)
            for n,d in q.items():
                if n not in self.p.old or d.shape!=self.p.old[n].shape or not np.isfinite(d).all():raise ValueError('invalid field '+n)
                if n in dest:dest[n]+=d
                else:dest[n]=np.array(d,copy=True)
        return dest
    def vertices(self,profile):return {**self.p.old,**{n:self.p.old[n]+d for n,d in self.deltas(profile).items()}}
    def measure(self,verts,projector,buf=None):
        if buf is None:buf=projector.raster(verts)
        masks={}
        for s in ('L','R'):
            masks['eye_'+s]=projector.eye_mask(buf,s);masks['iris_'+s]=projector.iris_mask(buf,s);masks['pupil_'+s]=projector.pupil_mask(buf,s)
        masks['brow_L']=projector.brow_mask(buf,'L')
        masks['forehead']=projector.forehead_mask(buf,self.roi)
        tracks={k:self.p.tracked(b,verts) for k,b in self.bindings.items()}
        masks['lips']=polygon(self.N,tracks['lips'])
        scores={k:iou(masks[k],v) for k,v in self.target_masks.items()}
        # Separate point metric; no depth inferred and no nose anchor in nose score.
        ipd=float(np.linalg.norm(self.ref['anchors'][0]-self.ref['anchors'][1]))
        nose=meanerr(tracks['nose'],self.ref['nose'])/ipd
        metrics={'region_iou':scores,'five_region_mean_iou':float(np.mean([scores[k] for k in ('eye_L','eye_R','brow_L','forehead','lips')])),
                 'eyes_lips_mean_iou':float(np.mean([scores[k] for k in ('eye_L','eye_R','lips')])),
                 'all_visible_masks_mean_iou':float(np.mean(list(scores.values()))),'nose_point_agreement':max(0.,1.-nose),
                 'nose_mean_error_ipd':nose,'mouth_seam_mean_error_ipd':meanerr(tracks['mouth_seam'],self.ref['mouth_seam'])/ipd,
                 'method':'actual depth-tested GLB eye/iris/pupil and brow fiber masks, visible forehead skin; tracked body-surface barycentric lip/nose marks; manually traced reference, not official human likeness'}
        return {'masks':masks,'tracks':tracks,'metrics':metrics}
    def features(self,masks,tracks):
        res=[]
        def add(a,weight):res.extend(np.asarray(a,float).ravel()*weight/np.sqrt(np.asarray(a).size))
        for s in ('L','R'):
            # Aperture geometry shape+angle, 7 upper/lower cuts.
            add(rows(masks['eye_'+s]),1.5)
            for tag in ('pupil','iris'):
                stats=mask_stats(masks[tag+'_'+s]);add(stats[:4] if stats is not None else np.array([-100,-100,0,0]),.85 if tag=='pupil' else .45)
        add(rows(masks['brow_L']),1.2)
        add(fixed_rows(masks['forehead'],self.hair_rows),.95)
        add(tracks['lips'],.8);add(tracks['mouth_seam'],.35);add(tracks['nose'],.65)
        return np.array(res)
    def residual(self,measure):return self.features(measure['masks'],measure['tracks'])-self.target_feat
    def guard(self,verts):
        report={}
        for n,v in verts.items():
            d=v-self.p.old[n]
            if np.max(np.abs(d))<1e-10:continue
            old,area=directions(self.p.t[n],self.p.old[n]);new,na=directions(self.p.t[n],v);ok=area>5e-11
            rev=int(np.sum(np.sum(old[ok]*new[ok],axis=1)<0))
            rat=float(np.min(na[ok]/area[ok])) if ok.any() else 1.
            report[n]={'minimum_area_ratio':rat,'reversals':rev,'max_displacement_mm':float(np.linalg.norm(d,axis=1).max()*1000)}
            if rat<.32 or rev:raise ValueError(f'{n} area/reversal {rat:.4f}/{rev}')
        if not report:raise ValueError('No effect')
        return report
    def export(self,profile,path,receipt):
        if path.exists():raise ValueError('Fresh output required')
        d,b=glb(self.source);buf=bytearray(b);mesh={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
        vs=self.vertices(profile);qc=self.guard(vs)
        changed=[]
        for n,m in mesh.items():
            delta=vs[n]-self.p.old[n]
            if np.max(abs(delta))>1e-10:
                append_sparse_delta(d,buf,m,'v11_character_profile_delta',delta);m['weights'][-1]=1.;changed.append(n)
        d['extras']['portrait_profile_v11']={'purpose':'character_specific_profile_not_common','neutral_source_sha256':sha(self.source),'values':profile,'approved':False,'depth_inferred':False}
        pack(d,buf,path)
        struct=audit(path)
        if struct['errors']:raise ValueError(str(struct['errors']))
        final=Projector(path,self.N)
        for n in vs:
            if np.max(np.abs(vs[n]-final.old[n]))>2e-7:raise ValueError('Reload mismatch '+n)
        measure=self.measure(final.old,final)
        result={'source_sha256':sha(self.source),'output_sha256':sha(path),'profile':profile,'geometry':qc,'structure':struct,'metrics':measure['metrics'],'approved':False,'neutral_unchanged':True}
        write(receipt,result)
        return measure,result
    def save_mask(self,meas,path):
        rgb=np.zeros((self.N,self.N,3),np.uint8)
        colors={'eye_L':(80,210,250),'eye_R':(80,210,250),'iris_L':(255,165,0),'iris_R':(255,165,0),'pupil_L':(160,40,40),'pupil_R':(160,40,40),'brow_L':(255,220,60),'forehead':(75,80,75),'lips':(250,120,180)}
        for k in ['forehead','brow_L','eye_L','eye_R','iris_L','iris_R','pupil_L','pupil_R','lips']:rgb[meas['masks'][k]]=colors[k]
        Image.fromarray(rgb).save(path)
    def choose_keys(self):
        return [k for k,r in self.R.items() if not k.startswith('brow.R.') and not ('part.' in k)] # left brow occluded; roots unobserved
    def jacobian(self,keys,profile,base_m,scale=.30):
        # Derivative probes are actual front geometry projections, not rounds/final candidates.
        # One independent one-sided probe per key: <100 trials per round bound.
        J=np.zeros((self.target_feat.size,len(keys)));rows0=self.features(base_m['masks'],base_m['tracks'])
        limits=[];fail=[]
        for i,k in enumerate(keys):
            reg=self.R[k];lo,hi=reg['minimum'],reg['maximum'];width=(hi-lo)/2.;v=profile[k]
            dv=width*scale if v+width*scale<=hi else -width*scale
            limits.append(width)
            try:
                pp={**profile,k:float(v+dv)}
                m=self.measure(self.vertices(pp),self.p);J[:,i]=(self.features(m['masks'],m['tracks'])-rows0)/(dv/width)
            except (ValueError,ArithmeticError) as ex:fail.append({'control':k,'reason':str(ex)})
        return J,np.array(limits),fail
    def run(self,out,rounds):
        out=Path(out);out.mkdir(exist_ok=True,parents=True)
        if rounds<1 or rounds>5:raise ValueError('Authorized rounds max 5')
        self.keys=self.choose_keys();keys=self.keys
        p=self.profile.copy();best=self.base
        self.save_mask({'masks':self.target_masks},out/'target_masks.png')
        self.save_mask(best,out/'round0_masks.png');write(out/'round0_receipt.json',{'profile':p,'metrics':best['metrics'],'source_sha256':sha(self.source),'approved':False})
        history=[];best_round=0;J=None;limits=None
        # Fixed profile; selected candidate only when composite measured error decreases AND masks not worse materially.
        def loss(m):return float(np.mean(self.residual(m)**2))
        for num in range(1,rounds+1):
            print(f'ROUND {num} base={best_round} loss={loss(best):.4f} score={best["metrics"]["five_region_mean_iou"]:.4f}',flush=True)
            # refresh derivatives after the first large correction and at round4.
            if J is None or num in (2,4):
                J,limits,fail=self.jacobian(keys,p,best);write(out/f'round{num}_probe.json',{'keys':keys,'jacobian_shape':list(J.shape),'observable_nonzero':int(np.count_nonzero(np.linalg.norm(J,axis=0)>1e-7)),'failed':fail});np.save(out/f'round{num}_jacobian.npy',J)
                print('  actual projection derivatives',len(keys),len(fail),flush=True)
            x=np.array([p[k] for k in keys]);lo=np.array([self.R[k]['minimum'] for k in keys]);hi=np.array([self.R[k]['maximum'] for k in keys])
            res=self.residual(best)
            # Damped bounded least squares across per-part projection response.
            reg=1.25 if num<3 else 2.2
            a=np.vstack([J,np.eye(len(keys))*reg]);b=np.r_[-res,np.zeros(len(keys))]
            reach=.75 if num<3 else .46
            bound_lo=np.maximum((lo-x)/limits,-reach);bound_hi=np.minimum((hi-x)/limits,reach)
            bound_lo=np.minimum(bound_lo,bound_hi-1e-10)
            opt=lsq_linear(a,b,bounds=(bound_lo,bound_hi),max_iter=70).x*limits
            attempts=[];chosen=None
            # Safety and numerical descent are checked before export. Explicit rejection, no hidden clamp.
            for factor in (1.,.65,.40,.22,.10):
                trial={**p,**{k:float(np.clip(v,self.R[k]['minimum'],self.R[k]['maximum'])) for k,v in zip(keys,x+factor*opt)}}
                try:
                    v=self.vertices(trial);self.guard(v);m=self.measure(v,self.p)
                    attempts.append({'factor':factor,'profile':trial,'loss':loss(m),'metrics':m['metrics'],'safe':True})
                    if chosen is None or loss(m)<chosen[0]:chosen=(loss(m),trial,m)
                except (ValueError,ArithmeticError,AssertionError) as ex:attempts.append({'factor':factor,'reason':str(ex),'safe':False})
            if chosen is None:
                # No unsafe profile export. Preserve rejection and continue remaining authorized rounds.
                record={'round':num,'accepted':False,'rejected_all':True,'attempts':attempts,'best_round':best_round}
                history.append(record);write(out/'history.json',history);J=None;continue
            _,trial,m=chosen
            fp=out/f'round{num}.glb';rp=out/f'round{num}_receipt.json'
            m,receipt=self.export(trial,fp,rp);self.save_mask(m,out/f'round{num}_masks.png')
            accepted=loss(m)<loss(best)-1e-6 and m['metrics']['five_region_mean_iou']>=best['metrics']['five_region_mean_iou']-.012
            if accepted:p=trial;best=m;best_round=num
            history.append({'round':num,'accepted':bool(accepted),'loss':loss(m),'metrics':m['metrics'],'best_round':best_round,'attempts':attempts,'profile_file':rp.name,'output_sha256':receipt['output_sha256']})
            write(out/'history.json',history);write(out/'best.json',{'best_round':best_round,'profile':p,'metrics':best['metrics'],'source_sha256':sha(self.source),'original_new_rounds':num,'old_rounds_preserved':7,'approved':False})
            print(f'  score={m["metrics"]["five_region_mean_iou"]:.4f} accepted={accepted} best={best_round}',flush=True)
        write(out/'best.json',{'best_round':best_round,'profile':p,'metrics':best['metrics'],'source_sha256':sha(self.source),'original_new_rounds':rounds,'old_rounds_preserved':7,'approved':False})
        return history
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('target');ap.add_argument('out');ap.add_argument('--rounds',type=int,default=5)
    a=ap.parse_args();Fit(a.source,a.target).run(a.out,a.rounds)
