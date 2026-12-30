import argparse,json,time
from pathlib import Path
import numpy as np
from portrait_eyes_v13 import REGISTRY,fields
from portrait_profile_v12 import guard
from local_mannequin_v5 import Model,effective
from portrait_projection_v11 import Projector,iou
from portrait_eyes_lips_v12 import _lash_binding
from anatomical_precision_v4 import aperture
p=argparse.ArgumentParser();p.add_argument('src');p.add_argument('out');a=p.parse_args()
m=Model(a.src);v={n:effective(m,n) for n in m.mesh};t=m.t
out=Path(a.out);ts=time.time();rec={'source':a.src,'reference_used':False,'axes':len(REGISTRY),'endpoints':{},'mixed':[]}
for k,spec in REGISTRY.items():
    rec['endpoints'][k]=[]
    for factor in (-1.,-.5,.5,1.):
        value=spec['max']*factor
        try:
            d=fields(v,t,{k:value});q=guard(v,t,d)
            side=k.split('_')[2];wrong=[n for n in d if n!='ContinuousBody' and n.endswith('_'+('L' if side=='R' else 'R'))]
            if wrong:raise ValueError('Opposite part moved: '+str(wrong))
            mx=max(np.max(np.linalg.norm(dd,axis=1))*1000 for dd in d.values())
            if mx<=1e-5:raise ValueError('No physical motion')
            # Same-side iris/pupil ring independence.
            if 'iris_' in k or 'pupil_' in k:
                dd=d['Eyeball_'+side];other=dd[200:220] if 'iris_' in k else dd[256:276]
                if np.any(abs(other)>1.e-10):raise ValueError('Other texture cap boundary moved')
            rec['endpoints'][k].append({'value':value,'ok':True,'min_area':min(x['min_area_ratio'] for x in q.values()),'max_displacement_mm':float(mx)})
        except Exception as e:rec['endpoints'][k].append({'value':value,'ok':False,'error':str(e)})
    if len(rec['endpoints'])%10==0:out.write_text(json.dumps(rec,indent=2));print('axes',len(rec['endpoints']), 'seconds',time.time()-ts,flush=True)
# Opposite signed anatomy examples using no reference marks or fitting.
for knd in ('narrow','wide','mixed'):
    prof={}
    for s in 'LR':
        for k in range(1,10):
            q=k/10
            if knd=='narrow':u,l=-.00035*np.sin(np.pi*q),.00035*np.sin(np.pi*q)
            elif knd=='wide':u,l=.0003*np.sin(np.pi*q),-.0003*np.sin(np.pi*q)
            else:u,l=.00028*np.cos(np.pi*q),.00028*np.cos(np.pi*q)
            prof[f'v13_eye_{s}_upper_k{k:02d}']=u;prof[f'v13_eye_{s}_lower_k{k:02d}']=l
        prof[f'v13_eye_{s}_outer_dy']=.00025 if knd=='mixed' else -.00012
        prof[f'v13_eye_{s}_iris_radius_x']=.04
        prof[f'v13_eye_{s}_pupil_dx']=.00025 if s=='L' else -.00025
        prof[f'v13_eye_{s}_pupil_radius_y']=.045
    try:
        d=fields(v,t,prof);g=guard(v,t,d);nv={**v,**{n:v[n]+a for n,a in d.items()}}
        ar={}
        for s in 'LR':
            x,lo,hi=aperture(v['ContinuousBody'],t['ContinuousBody'],v['Eyeball_'+s],t['Eyeball_'+s])
            bx,bl,bh=aperture(nv['ContinuousBody'],t['ContinuousBody'],nv['Eyeball_'+s],t['Eyeball_'+s])
            ar[s]={'before_max_height_mm':float((hi-lo).max()*1000),'after_max_height_mm':float((bh-bl).max()*1000),'before_area_mm2':float(np.trapz(hi-lo,x)*1e6),'after_area_mm2':float(np.trapz(bh-bl,bx)*1e6)}
        # Reuse V12 source-triangle attachment, preserve original root offset to <1e-8.
        errs=[]
        for n in d:
            if not n.startswith('Lashes_'):continue
            ids,w=_lash_binding(v,t,n);tri=v['ContinuousBody'][ids];tri2=nv['ContinuousBody'][ids]
            a0=tri[:,1]-tri[:,0];b0=tri[:,2]-tri[:,0];a1=tri2[:,1]-tri2[:,0];b1=tri2[:,2]-tri2[:,0]
            n0=np.cross(a0,b0);n0/=np.linalg.norm(n0,axis=1)[:,None];n1=np.cross(a1,b1);n1/=np.linalg.norm(n1,axis=1)[:,None]
            p0=np.einsum('ij,ijk->ik',w,tri);p1=np.einsum('ij,ijk->ik',w,tri2)
            q0=v[n].reshape(-1,6,4,3).mean(2);q1=nv[n].reshape(-1,6,4,3).mean(2)
            errors=np.abs(np.sum((q1[:,0]-p1)*n1,axis=1)-np.sum((q0[:,0]-p0)*n0,axis=1));errs.extend(errors.tolist())
        rec['mixed'].append({'name':knd,'ok':True,'min_area':min(x['min_area_ratio'] for x in g.values()),'aperture':ar,'lash_root_signed_offset_error_m':max(errs,default=0.),'profile':prof})
    except Exception as e:rec['mixed'].append({'name':knd,'ok':False,'error':str(e)})
    out.write_text(json.dumps(rec,indent=2));print('mixed',rec['mixed'][-1]['name'],rec['mixed'][-1]['ok'],flush=True)
rec['individual_samples']=sum(len(x) for x in rec['endpoints'].values());rec['individual_pass']=sum(x['ok'] for l in rec['endpoints'].values() for x in l);out.write_text(json.dumps(rec,indent=2));print(rec['individual_pass'],rec['individual_samples'],flush=True)
