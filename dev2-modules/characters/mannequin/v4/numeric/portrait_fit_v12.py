"""V12 projected part regression. Original-image run is explicitly gated.
Synthetic/formation testing uses portrait_profile_v12 and never consumes a
new original frame. Replays immutable source and logs every tested proposal.
"""
import argparse,json,subprocess,sys,math
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
from portrait_profile_v12 import Geometry,registry,guard,STAGES,sha
from portrait_measure_v12 import Measure,REGIONS
from portrait_projection_v11 import Projector

def write(path,v):Path(path).write_text(json.dumps(v,ensure_ascii=False,indent=2))
def metrics(m):return m['metrics']
def select(spec):
    """Only frontal observable parameters. Calibration/material and depths not guessed.
    Pick a bounded, deterministic subset of <=70 axes for <=100 candidates/pass."""
    eyes=[];brows=[];mouth=[];outline=[];nose=[];hair=[]
    for k,r in spec.items():
        if r.get('observable')=='depth_requires_multiview' or r.get('observation')=='anatomical_safety_only':continue
        stage=r['stage'];name=r['native_id']
        if stage=='eye11':
            if name.startswith('eye_') and any(name.endswith('_'+q) for q in ('dx','dy','width','tilt','gaze_x','gaze_y','iris_scale','pupil_scale')):eyes.append(k)
            if name.startswith('mouth_') and any(name.endswith('_'+q) for q in ('dx','dy','width','upper','lower','tilt')):mouth.append(k)
        elif stage=='nose11':
            if name.startswith('brow.L.'):brows.append(k)
        elif stage=='eye12':
            if 'eye_' in name and any(name.endswith('_'+q) for q in ('upper_inner_arc','upper_mid_arc','upper_outer_arc','lower_inner_arc','lower_mid_arc','lower_outer_arc','pupil_dx','pupil_dy','pupil_oval')):eyes.append(k)
            elif 'lip_' in name and any(q in name for q in ('cupid_','corner_curl','lower_curve_center')):mouth.append(k)
        elif stage=='face12':
            (outline if name.startswith('outline.') else nose).append(k)
        elif stage=='hair12' and not name.endswith('clearance_repair'):hair.append(k)
    # Rotate within each prioritized part across passes; do not silently treat
    # unselected or unobservable axes as evaluated or proven.
    return {'eyes':eyes,'brow':brows,'mouth':mouth,'outline':outline,'nose':nose,'hair':hair}
def choose(groups,num):
    budgets={'eyes':22,'brow':7,'mouth':9,'outline':10,'nose':9,'hair':10}
    allk=[]
    for g,ks in groups.items():
        n=min(len(ks),budgets[g]);start=((num-1)*n)%max(1,len(ks))
        allk+= [ks[(start+i)%len(ks)] for i in range(n)]
    return list(dict.fromkeys(allk))
def loss(measure,m):
    e=measure.residual(m);s=m['metrics']['region_iou']
    # Balance per-part errors with normalized residual; prioritize weak masks.
    parts=[s[k] for k in ('eye_L','eye_R','pupil_L','pupil_R','iris_L','iris_R','brow_L','forehead','lips','jaw')]
    deficit=np.maximum(0,.90-np.array(parts))
    return float(np.mean(e**2)+110*np.mean(deficit**2))
def fixture(geo,vertices,out):
    files={'source_sha':np.array(sha(geo.source)),'candidate_sha':np.array('in-memory-trial')}
    for n,x in geo.old.items():
        if n!='ContinuousBody' and not n.startswith('Hair_'):continue
        t=geo.t[n];y=vertices[n]
        if n=='ContinuousBody':t=t[np.any(x[t,1]>1.438,axis=1)]
        files[n+'__old']=x.astype('f4');files[n+'__new']=y.astype('f4');files[n+'__tri']=t.astype('i4')
    np.savez_compressed(out,**files)
def collision_audit(geo,v,root,tag):
    # Actual triangle BVH. Never accept a new distal contact or newly intersecting
    # same-strand/head pair, even when the score rises. Preexisting contact retained.
    f=root/(tag+'_collision_fixture.npz');fixture(geo,v,f)
    scripts=Path(__file__).resolve().parents[1]
    for script,out in (('audit_portrait_contact_v11.py','contact'),('audit_local_collision_v10.py','self')):
        rp=root/(tag+'_'+out+'.json');log=root/(tag+'_'+out+'.log')
        with log.open('w') as h:
            q=subprocess.run(['blender','-b','-t','2','-P',str(scripts/script),'--',str(f),str(rp)],stdout=h,stderr=subprocess.STDOUT)
        if q.returncode or not rp.exists():return False,{'error':out+' audit failed'}
    co=json.loads((root/(tag+'_contact.json')).read_text());se=json.loads((root/(tag+'_self.json')).read_text())
    added=sum(i['additional_pairs'] for i in co['checks'].values());selfnew=sum(i['new_pairs'] for i in se['checks'].values())
    return not (added or selfnew),{'new_distal_contact_pairs':added,'new_head_or_same_strand_pairs':selfnew}
def oral_guard(geo,v):
    from check_oral_r10 import inspect_meshes
    from dental_surface_v4 import probe
    get=lambda n:(v[n],geo.t[n]);coarse=inspect_meshes(get,geo.model.mesh);fine,holes=probe(get,geo.model.mesh)
    return not(coarse or fine or holes),{'coarse':coarse,'fine':fine,'holes':holes}
def run(source,anchor,target,output,rounds,authorization):
    if authorization!='owner-approved-separate-frame':raise ValueError('Explicit new original regression frame approval required')
    if not 1<=rounds<=5:raise ValueError('Round cap 5')
    out=Path(output)
    if out.exists():raise ValueError('New output directory mandatory; never reset history')
    out.mkdir(parents=True)
    m=Measure(source,anchor,target);g=Geometry(source);sp=registry();groups=select(sp)
    profile={};best=m.evaluate();history=[];write(out/'baseline.json',metrics(best));best_round=0
    for num in range(1,rounds+1):
        keys=choose(groups,num);basev=g.deform(profile);base=m.evaluate(basev);b=m.features(base['masks'],base['tracks']);r=m.residual(base)
        J=np.zeros((len(b),len(keys)));width=[];probes=[]
        # Actual projected local derivatives. Head field stage uses current
        # geometry, approximate Jacobian only; exact new profile rebuilt below.
        for i,k in enumerate(keys):
            s=sp[k];scale=(s['maximum']-s['minimum'])/2;step=.25*scale;value=profile.get(k,0.)
            if value+step>s['maximum']:step=-step
            width.append(scale)
            try:
                stage=s['stage'];d=STAGES[stage].fields(basev,g.t,{s['native_id']:step})
                q={**basev,**{n:basev[n]+v for n,v in d.items()}}
                q=m.evaluate(q);J[:,i]=(m.features(q['masks'],q['tracks'])-b)/(step/scale)
                probes.append({'key':k,'step':step,'response':float(np.linalg.norm(J[:,i]))})
            except (ValueError,AssertionError,ArithmeticError) as ex:probes.append({'key':k,'rejected':str(ex)})
        np.save(out/f'round{num}_jacobian.npy',J)
        width=np.array(width);x=np.array([profile.get(k,0.) for k in keys]);lo=np.array([sp[k]['minimum'] for k in keys]);hi=np.array([sp[k]['maximum'] for k in keys])
        reach=.72 if num<=2 else .45;lower=np.maximum((lo-x)/width,-reach);upper=np.minimum((hi-x)/width,reach);lower=np.minimum(lower,upper-1e-10)
        sol=lsq_linear(np.vstack([J,np.eye(len(keys))*1.6]),np.r_[-r,np.zeros(len(keys))],bounds=(lower,upper),max_iter=80).x*width
        attempts=[];choices=[]
        for factor in (1.,.67,.40,.22,.10):
            p={**profile,**{k:float(np.clip(v,sp[k]['minimum'],sp[k]['maximum'])) for k,v in zip(keys,x+factor*sol)}}
            try:
                ds=g.fields(p);guard(g.old,g.t,ds);v={**g.old,**{n:g.old[n]+d for n,d in ds.items()}};q=m.evaluate(v)
                before=metrics(best)['region_iou'];after=metrics(q)['region_iou']
                # Require limited part regression and better compound objective.
                bad=[k for k in ('eye_L','eye_R','lips','jaw','forehead','brow_L') if after[k]<before[k]-.055]
                l=loss(m,q);a={'factor':factor,'profile':p,'loss':l,'metrics':metrics(q),'large_part_regressions':bad}
                attempts.append(a)
                if l<loss(m,best)-1e-6 and not bad:choices.append((l,p,v,q,a))
            except (ValueError,AssertionError,ArithmeticError) as ex:attempts.append({'factor':factor,'rejected':str(ex)})
        accepted=False;candidate=None
        for j,(_,p,v,q,a) in enumerate(sorted(choices,key=lambda z:z[0])):
            ok,contact=collision_audit(g,v,out,f'round{num}_trial{j}')
            a['contact_audit']=contact
            if not ok:continue
            oral,report=oral_guard(g,v);a['oral_audit']=report
            if not oral:continue
            glbpath=out/f'round{num}.glb';rr=g.export(p,glbpath,out/f'round{num}_receipt.json')
            pp=Projector(glbpath);real=m.evaluate(pp.old,pp)
            if abs(loss(m,real)-loss(m,q))>.01:raise ValueError('Serialized projector mismatch')
            profile=p;best=real;best_round=num;accepted=True;candidate=rr['output_sha256'];break
        history.append({'round':num,'probe_count':len(probes),'proposal_count':len(attempts),'probes':probes,'attempts':attempts,'accepted':accepted,'selected_sha':candidate,'best_round':best_round,'best_metrics':metrics(best)})
        write(out/'history.json',history);write(out/'best.json',{'profile':profile,'best_round':best_round,'metrics':metrics(best),'new_rounds_used':num,'approved':False})
        print(f'round {num} accepted={accepted} six-region={metrics(best)["six_region_mean_iou"]:.3f}',flush=True)
    return history
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','anchor','target','output'):p.add_argument(k)
    p.add_argument('--rounds',type=int,default=5);p.add_argument('--authorization',required=True);a=p.parse_args()
    run(a.source,a.anchor,a.target,a.output,a.rounds,a.authorization)
