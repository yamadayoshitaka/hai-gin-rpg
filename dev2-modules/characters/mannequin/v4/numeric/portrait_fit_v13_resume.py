"""Authorized V13 high density 5-round fit; 3 independent part optimizers per
round, <=100 measured attempts total. All prior source and history immutable.
Only V13 local shape paths selected. Never infer hidden depth from portrait.
"""
import argparse,json,math,time
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
from portrait_profile_v13_guarded import Geometry,registry,guard,sha
from portrait_measure_v13 import DenseMeasure,CropProjector
from portrait_fit_v12 import collision_audit,oral_guard

def write(p,d):Path(p).write_text(json.dumps(d,indent=2))
def groupkeys(reg,g):
    if g=='hair':return [k for k,v in reg.items() if v['stage']=='hair13guard' and '.edge_x_' in k]
    return [k for k,v in reg.items() if v['stage']=='eye13' and v['group']=='eye_'+g]
def objective_score(v,g):
    if g=='hair':return v['forehead']
    a=np.array([v[k+g] for k in ('eye_','iris_','pupil_')])
    return float(.35*a[0]+.25*a[1]+.25*a[2]+.15*a.min())
def guard_scores(before,after,g):
    # No eye group or hair group may push other monitored parts materially
    # backwards. Hair must preserve both previously optimized visible eyes.
    tol=.006
    if g=='hair':
        return all(after[k]>=before[k]-tol for k in before if k!='forehead')
    # Ignore forehead pixel fluctuations caused by eye shape, but keep it stable.
    return all(after[k]>=before[k]-(.009 if k.endswith(g) else .006) for k in before)
def trial(source,target,root,prior,rounds=5,auth=''):
    if auth!='owner-approved-v13-five-round-frame':raise ValueError('Explicit separate V13 frame approval required')
    if rounds!=5:raise ValueError('Only remaining parts of original 5-frame allowed')
    prior=Path(prior); oldhist=json.loads((prior/'history.json').read_text()); event=json.loads((prior/'round4_interruption.json').read_text())
    assert [h['round'] for h in oldhist]==[1,2,3] and event['round']==4
    assert str(source)==json.loads((prior/'best.json').read_text())['best_file']
    root=Path(root)
    if root.exists():raise ValueError('Use fresh directory; never reset history')
    root.mkdir(parents=True)
    current=Path(source);reg=registry();m=DenseMeasure(current,target);crop=m.crop
    base=m.measure(detail=True);write(root/'baseline.json',base)
    write(root/'authorization.json',{'authorization':'explicit user approval separate V13 max5','source_sha256':sha(current),'target_sha256':sha(target),'rounds_cap':rounds,'previous_history_preserved':True})
    print('baseline',json.dumps(base['visible_iou']),flush=True)
    history=[]
    for r in (4,5):
        stages=[];attempts_used=4 if r==4 else 0
        # Eyes independent; alternate ordering to prevent one side priority.
        for part in (('R','L','hair') if r%2 else ('L','R','hair')):
            m=DenseMeasure(current,target,crop=crop);g=Geometry(current);base=m.measure()
            keys=groupkeys(reg,part);sc=[];pbase=base['visible_iou']
            hidden=part!='hair'
            vs,b,res=m.part_eval(None,part,hidden=hidden)
            J=np.zeros((len(b),len(keys)));probes=[]
            print(f'round {r} {part} start {len(keys)} probes score {objective_score(pbase,part):.4f}',flush=True)
            reused=(r==4 and part=='L')
            if reused:
                J=np.load(prior/'round4_L_jacobian.npy')
                probes=json.loads((prior/'round4_L_probes.json').read_text())
                assert [x['key'] for x in probes]==keys and J.shape==(len(b),len(keys))
                sc=[(reg[k]['maximum']-reg[k]['minimum'])/2 for k in keys]
                attempts_used+=len(keys)
            for i,k in enumerate(keys) if not reused else ():
                s=reg[k];scale=(s['maximum']-s['minimum'])/2;step=scale*.28
                if step>s['maximum']:step=-step
                sc.append(scale);attempts_used+=1
                try:
                    d=g.fields({k:step});v={**g.old,**{n:g.old[n]+x for n,x in d.items()}}
                    _,f,_=m.part_eval(v,part,hidden=hidden)
                    J[:,i]=(f-b)/(step/scale)
                    probes.append({'key':k,'step':step,'response':float(np.linalg.norm(J[:,i]))})
                except (ValueError,AssertionError,ArithmeticError) as e:probes.append({'key':k,'rejected':str(e)})
            np.save(root/f'round{r}_{part}_jacobian.npy',J)
            write(root/f'round{r}_{part}_probes.json',probes)
            good=np.linalg.norm(J,axis=0)>1e-8;sc=np.array(sc);active=[k for k,z in zip(keys,good) if z]
            choices=[];attempts=[]
            if active:
                w=sc[good];X=J[:,good];lo=np.array([reg[k]['minimum'] for k in active])/w;hi=np.array([reg[k]['maximum'] for k in active])/w
                # Regularize densely spaced neighboring knots; per-axis bounds
                # still retained and every candidate receives geometric guard.
                def solve(sub):
                    x=X[:,sub];ww=w[sub];l=lo[sub];h=hi[sub]
                    return lsq_linear(np.vstack([x,np.eye(len(sub))*2.5]),np.r_[-res,np.zeros(len(sub))],bounds=(l,h),max_iter=80).x*ww
                ids=np.arange(len(active));sol=solve(ids)
                # Three full candidates plus a fourth single-family corrective
                # candidate. At most 88 probes + 12 proposals/pass.
                proposals=[(ids,sol,fac,'full') for fac in (1.,.55,.25)]
                if part=='hair':
                    sub=np.array([i for i,k in enumerate(active) if 'bias' in k or 'tilt' in k],int)
                    if len(sub):proposals.append((sub,solve(sub),.75,'global-edge'))
                    else:proposals.append((ids,sol,.10,'small-protected-edge'))
                else:
                    # Choose weaker of aperture vs cap, rather than trade them.
                    aper=pbase['eye_'+part];cap=min(pbase['iris_'+part],pbase['pupil_'+part])
                    sub=np.array([i for i,k in enumerate(active) if (any(x in k for x in ('iris_','pupil_'))==(cap<aper))],int)
                    if len(sub):proposals.append((sub,solve(sub),.75,'weaker-family'))
                for ii,vals,factor,kind in proposals:
                    p={active[i]:float(np.clip(v*factor,reg[active[i]]['minimum'],reg[active[i]]['maximum'])) for i,v in zip(ii,vals)}
                    a={'candidate':kind,'factor':factor,'profile':p};attempts_used+=1
                    try:
                        ds=g.fields(p);guard(g.old,g.t,ds);v={**g.old,**{n:g.old[n]+x for n,x in ds.items()}}
                        q=m.measure(v);s=q['visible_iou'];prior=objective_score(pbase,part);aft=objective_score(s,part)
                        a.update({'metrics':q,'part_score':aft,'no_regression_guard':guard_scores(pbase,s,part)})
                        if a['no_regression_guard'] and aft>prior+.0005:choices.append((aft,p,a))
                    except (ValueError,AssertionError,ArithmeticError) as e:a['rejected']=str(e)
                    attempts.append(a)
            accepted=None;origin=str(current)
            for j,(_,p,a) in enumerate(sorted(choices,key=lambda x:-x[0])):
                ds=g.fields(p);v={**g.old,**{n:g.old[n]+x for n,x in ds.items()}}
                safe,co=collision_audit(g,v,root,f'r{r}_{part}_trial{j}');a['contact_audit']=co
                if not safe:continue
                safe,oral=oral_guard(g,v);a['oral_audit']=oral
                if not safe:continue
                dst=root/f'round{r}_{part}.glb';rep=g.export(p,dst,root/f'round{r}_{part}_export.json')
                reload=DenseMeasure(dst,target,crop=crop);real=reload.measure()
                if max(abs(real['visible_iou'][k]-a['metrics']['visible_iou'][k]) for k in pbase)>.002:raise ValueError('Serialized projection mismatch')
                accepted={'file':str(dst),'sha256':rep['output_sha256'],'metrics':real,'profile':p};current=dst;break
            stages.append({'part':part,'reused_prior_derivatives':reused,'base':origin,'baseline':base,'probe_count':len(probes),'proposal_count':len(attempts),'probes':probes,'attempts':attempts,'accepted':accepted})
            write(root/f'round{r}_partial.json',{'round':r,'stages':stages,'attempts_used':attempts_used})
            print(f'round {r} {part} accepted {accepted is not None} valid-probes {sum(x.get("response",0)>1e-8 for x in probes)} score {objective_score((accepted or {"metrics":base})["metrics"]["visible_iou"],part):.4f}',flush=True)
        assert attempts_used<=100,attempts_used
        final=DenseMeasure(current,target,crop=crop).measure()
        h={'round':r,'status':'completed-after-continuation' if r==4 else 'completed','reserved_prior_proposal_attempts':4 if r==4 else 0,'stages':stages,'attempts_used':attempts_used,'best_file':str(current),'metrics':final}
        history.append(h);write(root/'history.json',history);write(root/'best.json',{'best_file':str(current),'rounds_used':r,'metrics':final,'quality_approved':False})
        print('COMPLETE',r,'tries',attempts_used,'scores',json.dumps(final['visible_iou']),flush=True)
    return history
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','target','output','prior'):p.add_argument(k)
    p.add_argument('--authorization',required=True);p.add_argument('--rounds',type=int,default=5)
    a=p.parse_args();trial(a.source,a.target,a.output,a.prior,a.rounds,a.authorization)
