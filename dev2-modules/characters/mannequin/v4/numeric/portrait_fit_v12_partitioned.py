"""Resume the same explicitly authorized 5-round frame after round3 interruption.
Each pass uses the last accepted serialized GLB as immutable base, independently
proposes facial and hair increments. Never weaken previous mesh/contact guards.
Preserve prior receipts; count the interrupted round towards the same budget.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
from portrait_fit_v12 import write,metrics,loss,collision_audit,oral_guard,select
from portrait_profile_v12 import Geometry,registry,guard,STAGES
from portrait_measure_v12 import Measure
from portrait_projection_v11 import Projector

def keys_for(groups):
    # Prioritize observable independent V12 eyelid/pupil shape, jaw, brow.
    e=groups['eyes']
    pupils=[k for k in e if any(x in k for x in ('pupil','gaze'))]
    arcs=[k for k in e if '_arc' in k]
    other=[k for k in e if k not in pupils+arcs]
    eyes=list(dict.fromkeys(pupils+arcs+other))
    return {'eyes':eyes[:30],'brow':groups['brow'][:7],'mouth':groups['mouth'][:7],
            'outline':groups['outline'][:10],'nose':groups['nose'][:5],'hair':groups['hair'][:10]}
def trial_fit(source,anchor,target,output,authorization,prior):
    if authorization!='owner-approved-separate-frame':raise ValueError('Not authorized')
    p=Path(prior); h=json.loads((p/'history.json').read_text())
    interruption=json.loads((p/'round3_interruption.json').read_text())
    if [x['round'] for x in h]!=[1,2] or interruption['round']!=3 or interruption['remaining_authorized_rounds']!=[4,5]:raise ValueError('Incompatible frame history')
    root=Path(output)
    if root.exists():raise ValueError('Use fresh output')
    root.mkdir()
    history=[];best_round=1;best_file=Path(source)
    spec=registry()
    groups=keys_for(select(spec));keys=list(dict.fromkeys(k for ids in groups.values() for k in ids))
    assert len(keys)<=70
    for num in (4,5):
        print('round',num,'begin partitioned',len(keys),'probes',flush=True)
        m=Measure(best_file,anchor,target);g=Geometry(best_file);base=m.evaluate();b=m.features(base['masks'],base['tracks']);r=m.residual(base)
        J=np.zeros((len(b),len(keys)));sc=[];probes=[]
        for i,k in enumerate(keys):
            s=spec[k];scale=(s['maximum']-s['minimum'])/2;step=.25*scale
            if step>s['maximum']:step=-step
            sc.append(scale)
            try:
                d=g.fields({k:step});v={**g.old,**{n:g.old[n]+x for n,x in d.items()}};q=m.evaluate(v)
                J[:,i]=(m.features(q['masks'],q['tracks'])-b)/(step/scale)
                probes.append({'key':k,'step':step,'response':float(np.linalg.norm(J[:,i]))})
            except (ValueError,AssertionError,ArithmeticError) as ex:probes.append({'key':k,'rejected':str(ex)})
        np.save(root/f'round{num}_jacobian.npy',J);write(root/f'round{num}_probes.json',probes)
        sc=np.asarray(sc)
        # Separate face/hair. Try local groups individually too, preserving budget.
        partitions={
             'face_all':['eyes','brow','mouth','outline','nose'],
             'eyes_brow':['eyes','brow'],
             'outline_nose':['outline','nose'],
             'eyes_only':['eyes'],
             'brow_only':['brow'],
             'mouth_only':['mouth'],
             'hair_only':['hair']}
        factors=(1.,.65,.35,.15)
        attempts=[];choices=[]
        for partition,gs in partitions.items():
            ids=[i for i,k in enumerate(keys) if any(k in groups[z] for z in gs) and np.linalg.norm(J[:,i])>1e-8]
            if not ids:continue
            use=[keys[i] for i in ids];w=sc[ids];X=J[:,ids]
            lo=np.array([spec[k]['minimum'] for k in use]);hi=np.array([spec[k]['maximum'] for k in use])
            lower=np.maximum(lo/w,-.85);upper=np.minimum(hi/w,.85)
            sol=lsq_linear(np.vstack([X,np.eye(len(ids))*1.8]),np.r_[-r,np.zeros(len(ids))],bounds=(lower,upper),max_iter=80).x*w
            for factor in factors:
                profile={k:float(np.clip(v*factor,spec[k]['minimum'],spec[k]['maximum'])) for k,v in zip(use,sol)}
                a={'partition':partition,'factor':factor,'profile':profile}
                try:
                    d=g.fields(profile);guard(g.old,g.t,d);v={**g.old,**{n:g.old[n]+x for n,x in d.items()}};q=m.evaluate(v)
                    before=metrics(base)['region_iou'];after=metrics(q)['region_iou']
                    bad=[k for k in ('eye_L','eye_R','lips','jaw','forehead','brow_L') if after[k]<before[k]-.055]
                    L=loss(m,q);a.update(loss=L,metrics=metrics(q),large_part_regressions=bad)
                    if L<loss(m,base)-1e-6 and not bad:choices.append((L,profile,a))
                except (ValueError,AssertionError,ArithmeticError) as ex:a['rejected']=str(ex)
                attempts.append(a)
        assert len(probes)+len(attempts)<=100
        accepted=False;candidate=None;best=base;best_input=best_file
        # Defer all expensive BVH checks until numeric candidates sorted. All
        # candidates count in budget, not a new original-image round.
        for j,(_,profile,a) in enumerate(sorted(choices,key=lambda x:x[0])):
            d=g.fields(profile);v={**g.old,**{n:g.old[n]+x for n,x in d.items()}}
            safe,ca=collision_audit(g,v,root,f'round{num}_trial{j}');a['contact_audit']=ca
            if not safe:continue
            safe,oa=oral_guard(g,v);a['oral_audit']=oa
            if not safe:continue
            dst=root/f'round{num}.glb';rr=g.export(profile,dst,root/f'round{num}_receipt.json')
            real=Projector(dst);q=m.evaluate(real.old,real)
            if abs(loss(m,q)-a['loss'])>.01:raise ValueError('Serialized projection mismatch')
            best=q;best_file=dst;best_round=num;candidate=rr['output_sha256'];accepted=True;break
        history.append({'round':num,'status':'completed','base_file':str(best_input),'strategy':'partitioned, incremental immutable base','probe_count':len(probes),'proposal_count':len(attempts),'probes':probes,'attempts':attempts,'accepted':accepted,'selected_sha':candidate,'best_round':best_round,'best_file':str(best_file),'best_metrics':metrics(best)})
        write(root/'history.json',history)
        write(root/'best.json',{'best_round':best_round,'best_file':str(best_file),'metrics':metrics(best),'total_new_rounds_charged':num,'approved':False})
        print('round',num,'accepted',accepted,'five',metrics(best)['v11_five_region_mean_iou'],'six',metrics(best)['six_region_mean_iou'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','anchor','target','output','prior'):p.add_argument(k)
    p.add_argument('--authorization',required=True);a=p.parse_args()
    trial_fit(a.source,a.anchor,a.target,a.output,a.authorization,a.prior)
