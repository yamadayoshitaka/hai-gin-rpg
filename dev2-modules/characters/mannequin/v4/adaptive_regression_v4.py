#!/usr/bin/env python3
"""Image-only, explicitly authorized dense-generation regression.

A separate generation is keyed by exact original/base SHA; the old ledger
is never reset. Real candidate GLB plus independent hair-on and bald renders
determine acceptance. Early stop after ineffective rounds. No quality approval.
"""
import argparse, concurrent.futures, hashlib, json, math, os, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.optimize import lsq_linear
from scipy.spatial import cKDTree
from PIL import Image
from fit_front_image import ROOT,NUMERIC,AXES,PIXEL_AXES,DETAIL_GROUP,HAIRLINE,digest,write,call,fingerprint,shape_diagnostics,joint_score,detail_proposal,geometric_seed
from front_metric_v4 import read_front,read_dense,compare_front,overlay,TARGET
from appearance_metric_v4 import appearance_metric,color_proposal
from intake_front_image import intake
from landmarks_v4 import LandmarkFailure
import precise_face_features

sys.path.insert(0,str(NUMERIC))
from audit_anatomy_glb_v4 import glb,read
from appearance_materials import specs
AUTH=ROOT/"regression-authorizations.json"

def authorization(source_hash,base_hash=None):
    if not AUTH.is_file():return None
    rows=json.loads(AUTH.read_text())["generations"]
    found=[r for r in rows if r["source_sha256"]==source_hash and (base_hash is None or r["base_sha256"]==base_hash)]
    if len(found)>1:raise ValueError("Ambiguous authorized generation")
    if not found:return None
    a=found[0]
    if not 1<=a["max_rounds"]<=10 or not 1<=a["max_candidates_per_round"]<=100:raise ValueError("Invalid authorization limits")
    return a

def generation_receipt(auth):
    p=ROOT/f"authorized-{auth['id']}-evidence.json"
    if not p.exists():return None
    d=json.loads(p.read_text())
    if d["source_sha256"]!=auth["source_sha256"] or d["base_sha256"]!=auth["base_sha256"] or d["generation_id"]!=auth["id"]:raise ValueError("Generation receipt identity mismatch")
    n=d["cumulative_rounds"]
    if not isinstance(n,int) or not 0<=n<=auth["max_rounds"] or len(d["rounds"])!=n:raise ValueError("Invalid generation round count")
    for i,r in enumerate(d["rounds"],1):
        if r["round"]!=i or len(r["trials"])>auth["max_candidates_per_round"]:raise ValueError("Invalid candidate or round history")
    if n>=auth["max_rounds"] or d.get("stop_reason")=="two_ineffective_rounds":raise ValueError("Authorized generation consumed or stopped; do not restart")
    return d

def objective(m):
    p=m["appearance"]["group_scores"];s=m["region_scores"]
    return float(.40*m["score"]+.40*m["appearance"]["score"]+.10*np.mean(list(s.values()))+.10*np.mean(list(p.values())))

def admissible(m,current):
    """Allow small tradeoffs only, retain actual best min/joint quality.
    The 95% target and anatomy/export guards are not relaxed.
    """
    return (objective(m)>objective(current)+.00025 and m["score"]>=current["score"]-.012
       and m["appearance"]["score"]>=current["appearance"]["score"]-.012
       and joint_score(m)>=joint_score(current)-.002
       and m["worst_point_error"]<=max(.10,current["worst_point_error"]+.018))

def compact_metrics(m):
    return {"landmark":m["landmark_only_score"],"boundary":m["score"],"appearance":m["appearance"]["score"],
            "legacy_appearance":m["appearance"]["legacy_proxy_score"],"joint":joint_score(m),"objective":objective(m),
            "worst_point_error":m["worst_point_error"],"shape_groups":m["region_scores"],
            "appearance_groups":m["appearance"]["group_scores"],"regions":{k:v.get("score") for k,v in m["appearance"]["regions"].items()}}

def prepare_response(doc,buf,defs):
    """Local observed curve sensitivity from the actual neutral GLB deltas.
    2D derivative only: nearest visible surface vertex blend; not a fitted
    image or evidence of hidden depth. Real renders validate each proposal.
    """
    data=json.loads((NUMERIC/"dense_surface_anchors_v4.json").read_text())
    ids=list(data["xy_m"]);xy=np.asarray([data["xy_m"][k] for k in ids]);ipd=data["neutral_camera"]["ipd_m"]
    m=next(doc["meshes"][n["mesh"]] for n in doc["nodes"] if n["name"]=="ContinuousBody")
    p=m["primitives"][0];v=read(doc,buf,p["attributes"]["POSITION"]).astype(float)
    # exclude rear head and internal mouth/teeth surfaces
    good=np.flatnonzero((v[:,2]>.112)&(v[:,1]>1.475)&(v[:,1]<1.59))
    tree=cKDTree(v[good,:2]);dist,ii=tree.query(xy,k=5)
    ix=good[ii];w=1/(dist+.0003)**2;w/=w.sum(1,keepdims=True)
    names=m["extras"]["targetNames"]
    allowed=set(k for keys in AXES.values() for k in keys)
    rows=[];keys=[];positives=[];negatives=[]
    idgroup={}
    for name,path in data["curves"].items():
        g="mouth" if name.startswith("lip") else "nose" if name.startswith("nose") else "eyes" if name.startswith("eye") else "brows"
        for i in path:idgroup[str(i)]=g
    for k,s in defs.items():
        if s.get("type")!="morph" or "ContinuousBody" not in s.get("nodes",[]):continue
        if not(k in allowed or k.startswith("detail_")) or s["group"] not in ("目","鼻","口","輪郭"):continue
        if k.startswith("detail_tearbag"):continue # no reliable frontal contour target for volume
        if s["group"]=="輪郭":continue # preserve historical coarse contour while refining central features
        a=[]
        for tag in s["targets"]:
            delta=read(doc,buf,p["targets"][names.index(tag)]["POSITION"])
            q=np.einsum("ij,ijk->ik",w,delta[ix])[:,:2]/ipd
            q[:,1]*=-1
            # do not infer motion from ambiguous near-back/front points
            q[dist[:,0]>.004]=0
            # For explicitly observed curve knot, use actual projected mesh
            # sensitivity while limiting it to plausible declared region.
            a.append(q)
        if max(np.linalg.norm(a[0]),np.linalg.norm(a[1]))<.004:continue
        keys.append(k);negatives.append(a[0]);positives.append(a[1])
        rows.append(DETAIL_GROUP.get(s["group"],{"輪郭":"contour"}.get(s["group"],"")))
    return {"ids":ids,"keys":keys,"neg":np.stack(negatives,axis=-1),"pos":np.stack(positives,axis=-1),"groups":rows,"idgroup":idgroup}

def surface_proposal(best,defs,metric,response,trust=.65,focus=None):
    resid=metric["dense_boundary"].get("local_residual_ipd",{})
    valid=np.array([k in resid and response["idgroup"].get(k)!="brows" for k in response["ids"]])
    if focus:valid&=np.array([response["idgroup"].get(k)==focus for k in response["ids"]])
    if not valid.any():return None
    y=np.array([resid.get(k,[0.,0.]) for k in response["ids"]])[valid,:].reshape(-1)
    old=np.array([best.get(k,defs[k]["default"]) for k in response["keys"]])
    A=np.where(old[None,None,:]>.04,response["pos"],np.where(old[None,None,:]<-.04,-response["neg"],.5*(response["pos"]-response["neg"])))
    A=A[valid,:,:].reshape(len(y),-1)
    # Mouth shape error currently dominates; trust-region solve uses a bounded
    # set of impactful columns, not 135 brute-force render passes.
    potency=np.abs(A.T@y)/(np.linalg.norm(A,axis=0)+.006)
    pool=[]
    for group,limit in (("eyes",3),("nose",3),("mouth",4)):
        if focus and group!=focus:continue
        ii=[i for i,g in enumerate(response["groups"]) if g==group and np.linalg.norm(A[:,i])>.003]
        pool.extend(sorted(ii,key=lambda i:-potency[i])[:limit])
    if not pool:return None
    C=A[:,pool];low=[];high=[]
    for i in pool:
        d=defs[response["keys"][i]]
        low.append(max(d["min"]-old[i],-trust));high.append(min(d["max"]-old[i],trust))
    keep=np.array(high)-np.array(low)>1e-6
    if not keep.any():return None
    pool=np.array(pool)[keep];C=C[:,keep];low=np.array(low)[keep];high=np.array(high)[keep]
    reg=.018
    rhs=np.r_[y*.72,np.zeros(len(pool))];M=np.vstack([C,np.eye(len(pool))*reg])
    fit=lsq_linear(M,rhs,bounds=(low,high),lsmr_tol="auto",max_iter=100)
    out=dict(best)
    for i,d in zip(pool,fit.x):
        if abs(d)>.025:out[response["keys"][i]]=round(float(old[i]+d),6)
    return out if out!=best else None

def pixel_proposal(best,defs,m,reference_extra,actual_extra,trust=.75,focus=None):
    q=color_proposal(m,best,defs) or dict(best)
    out=dict(best)
    def setv(k,v):
        if k not in defs:return
        d=defs[k];old=float(best.get(k,d["default"]))
        value=float(np.clip(old+trust*(v-old),d["min"],d["max"]))
        if abs(value-old)>.015:out[k]=round(value,6)
    for k,v in q.items():
        if focus and focus!="material" and not k.startswith(("appearance_"+focus+"_",)):continue
        if focus=="material" and not k.startswith("appearance_"):continue
        setv(k,v)
    if focus in (None,"eyes","lash","brow","material"):
        # Legacy ROI L/R refers to image left/right; schema uses anatomical sides.
        for s,imgside in (("L","R"),("R","L")):
            r=m["appearance"]["regions"]["iris_"+imgside]
            if r.get("state")!="measured":continue
            ar=np.asarray(r["reference_rgb_median"]);br=np.asarray(r["render_rgb_median"]);ratio=np.clip(ar/np.maximum(br,.04),.25,1.8)
            light=defs["iris_light_"+s]
            cur=best.get("iris_light_"+s,light["default"])
            setv("iris_light_"+s,cur*float(np.mean(ratio))**.95)
            hue=ratio/np.mean(ratio)
            for c,gain in zip(("red","green","blue"),hue):
                k=f"iris_{c}_{s}";setv(k,best.get(k,defs[k]["default"])*float(gain)**.8)
            if focus!="material" and reference_extra and actual_extra:
                k="iris_scale_"+s;r0=reference_extra[s]["iris_radius"];r1=actual_extra[s]["iris_radius"]
                setv(k,best.get(k,defs[k]["default"])*r0/max(r1,1e-6))
            # If visible lid strip is much brighter than reference, test larger
            # actual lash silhouette instead of pretending the surrounding skin is hair.
            if focus!="material" and m["appearance"]["regions"].get("lash_"+imgside,{}).get("score",1.)<.60:
                for part,axis,inc in (("upper","thickness",.55),("upper","length",.30),("lower","thickness",.30)):
                    k=f"lash_{part}_{s}_{axis}";setv(k,best.get(k,0.)+inc)
        for s in "LR" if focus!="material" else "":
            for section in ("head","arch","tail"):
                k=f"detail_brow_{s}_{section}_thickness";setv(k,best.get(k,0.)+.30)
    return out if out!=best else None

def visible_detail_trial(best,defs,m,extra_ref,trust=.12,sign=1):
    """Conservative frontal shading hypotheses for under-eye and visible brow.
    No hidden depth is measured; accept only after real GLB front comparison.
    The reference's occluded side cannot supply an accurate brow root map.
    """
    out=dict(best);ap=m["appearance"]["regions"]
    def add(k,step):
        if k not in defs:return
        d=defs[k];v=best.get(k,d["default"])
        w=float(np.clip(v+step,d["min"],d["max"]))
        if abs(w-v)>.015:out[k]=round(w,6)
    # Both eyelid-adjacent strips actually have visible ROI evidence, but
    # the sign of relief is a hypothesis, not a frontal depth measurement.
    side=min("LR",key=lambda s:ap.get("tearbag_anatomical_"+s,{}).get("score",1.))
    if ap.get("tearbag_anatomical_"+side,{}).get("state")=="measured":
        add(f"detail_tearbag_{side}_center_volume",sign*trust)
        add(f"detail_tearbag_{side}_center_crease",sign*trust)
    # Use the higher current brow ROI similarity for a bounded outline trial.
    # Similarity is not an occlusion confidence; this is only a hypothesis.
    side=max("LR",key=lambda s:ap.get("brow_anatomical_"+s,{}).get("score",0.))
    if ap.get("brow_anatomical_"+side,{}).get("state")=="measured":
        add(f"detail_brow_{side}_arch_thickness",sign*trust)
        add(f"detail_brow_{side}_tail_thickness",sign*trust*.7)
    return out if out!=best else None

def local_hair_proposal(best,defs,stage,sign,trust):
    # Original style cannot be inferred as a hidden root map. These are
    # bounded existing fringe/crown control hypotheses scored on actual pixels.
    groups=[
       ("hair_part_offset","hair_fringe_L_sweep","hair_fringe_R_sweep"),
       ("hair_fringe_L_length","hair_fringe_R_length","hair_temple_L_length","hair_temple_R_length"),
       ("hair_crown_volume","hair_crown_sweep","hair_side_L_sweep","hair_side_R_sweep")]
    out=dict(best)
    for k in groups[stage%len(groups)]:
        if k not in defs:continue
        d=defs[k];a=best.get(k,d["default"]);sgn=sign
        v=float(np.clip(a+sgn*trust,d["min"],d["max"]))
        if abs(v-a)>.03:out[k]=round(v,6)
    return out if out!=best else None

def run(source,base,out,rounds=10,per_round=3,jobs=2):
    source,base,out=map(lambda x:Path(x).resolve(),(source,base,out))
    sh,bh=digest(source),digest(base);auth=authorization(sh,bh)
    if auth is None:raise ValueError("No authorization for exact image/base generation")
    if not 1<=rounds<=auth["max_rounds"] or not 1<=per_round<=auth["max_candidates_per_round"] or not 1<=jobs<=2:raise ValueError("Unauthorized round/candidate/worker limit")
    prior=generation_receipt(auth);prior_rounds=prior["cumulative_rounds"] if prior else 0
    rounds=min(rounds,auth["max_rounds"]-prior_rounds)
    out.mkdir(parents=True,exist_ok=False)
    result={"generation_id":auth["id"],"source_sha256":sh,"base_sha256":bh,"prior_generation_rounds_preserved":auth["prior_generation_rounds_preserved"],"authorized_round_limit":auth["max_rounds"],"candidate_limit_per_round":per_round,"cumulative_rounds":prior_rounds,"rounds":prior["rounds"] if prior else [],"approved":False,"target_met":False,"target":TARGET,"state":"running","scope":"actual independent front renders, calibrated likeness unavailable","trial_samples":64,"final_samples":64}
    def checkpoint():write(out/"progress.json",result)
    checkpoint()
    doc,b=glb(base);defs=dict(doc["extras"]["v4_numeric_schema"]["controls"]);defs.update(specs(doc));response=prepare_response(doc,b,defs);del doc,b
    info=intake(source,out/"input");ref=Path(info["reference_image"])
    rp=read_front(ref);rd=read_dense(ref)
    try:extra_ref=precise_face_features.observe(ref)
    except LandmarkFailure:extra_ref=None
    threads=4
    def evaluate(values,folder):
        folder.mkdir()
        write(folder/"params.internal.json",{"values":values})
        call([sys.executable,NUMERIC/"apply_numeric.py",base,folder/"params.internal.json",folder/"candidate.glb",folder/"numeric.json"],folder/"apply.log")
        render=ROOT/"render_front_glb.py"
        call(["blender","-b","-t",threads,"--python-exit-code","1","-P",render,"--",folder/"candidate.glb",folder/"bald.png","--hide-hair","--samples","64","--threads",threads],folder/"bald.log")
        call(["blender","-b","-t",threads,"--python-exit-code","1","-P",render,"--",folder/"candidate.glb",folder/"hair.png","--samples","64","--threads",threads],folder/"hair.log")
        m=shape_diagnostics(ref,folder/"bald.png",compare_front(rp,read_front(folder/"bald.png")),rp,rd)
        m["appearance"]=appearance_metric(ref,folder/"hair.png",rp,m["alignment"],rd,detailed=True);m["joint_search_score"]=joint_score(m)
        try:m["supplemental_observations"]=precise_face_features.observe(folder/"bald.png")
        except LandmarkFailure:pass
        r=json.loads((folder/"numeric.json").read_text())
        write(folder/"metrics.json",m)
        return {"folder":folder,"metric":m,"actual":{k:r["applied_values"][k] for k in values},"numeric":r}
    def keep(c):
        for a,b in (("candidate.glb","best.glb"),("bald.png","best_bald.png"),("hair.png","best_actual.png"),("numeric.json","best_numeric.json"),("params.internal.json","best_params.internal.json"),("metrics.json","best_metrics.json")):
            shutil.copy2(c["folder"]/a,out/b)
        return c["metric"],c["actual"]
    def safe(v,folder):
        try:return evaluate(v,folder)
        except (LandmarkFailure,ValueError,RuntimeError,OSError,subprocess.SubprocessError) as e:
            detail=str(e)
            for n in ("apply.log","bald.log","hair.log"):
                p=folder/n
                if p.exists() and p.stat().st_size:detail+=" | "+p.read_text(errors="replace")[-500:]
            return {"folder":folder,"error":detail[-1600:]}
    try:
        # Re-evaluate the frozen previous profile, so both baseline and candidates
        # share exact source intake, renderer settings and metric version.
        values=prior["best_params_internal"]["values"] if prior else auth["initial_values"]
        # Baseline consumes first trial slot, and is recorded before evaluation.
        seen={fingerprint(values)}
        for old in result["rounds"]:
            for t in old["trials"]:
                if isinstance(t.get("requested"),dict):seen.add(fingerprint(t["requested"]))
        stale=int(prior.get("consecutive_ineffective_rounds",0)) if prior else 0;counter=0
        with TemporaryDirectory(dir=out) as td,concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            root=Path(td)
            record={"round":prior_rounds+1,"trials":[{"kind":"generation_baseline","requested":values,"state":"started"}]}
            result["rounds"].append(record);result["cumulative_rounds"]=len(result["rounds"]);checkpoint()
            base_c=safe(values,root/"baseline")
            if "error" in base_c:
                record["trials"][0].update(state="rejected",error=base_c["error"]);checkpoint();raise RuntimeError(base_c["error"])
            bm,bv=keep(base_c);baseline=compact_metrics(bm);result["baseline"]=prior.get("baseline",baseline) if prior else baseline
            record["trials"][0].update(state="measured",actual=bv,metrics=baseline,selected=True)
            shutil.copy2(out/"best_actual.png",out/"baseline_actual.png");shutil.copy2(out/"best_bald.png",out/"baseline_bald.png")
            result["best_params_internal"]={"values":bv};checkpoint();shutil.rmtree(base_c["folder"])
            for i in range(rounds):
                no=prior_rounds+i+1
                if i:
                    record={"round":no,"trials":[]};result["rounds"].append(record);result["cumulative_rounds"]=len(result["rounds"]);checkpoint()
                start=objective(bm);remaining=per_round-len(record["trials"])
                trust=.14 if i<2 else max(.075,.14*(.88**(i-1)))
                # At most two independent high-information proposals at once.
                # Alternate global local-surface solve, color/iris refinement,
                # prioritized mouth-only and actual hair shape hypotheses.
                weakest=min(bm["region_scores"],key=bm["region_scores"].get)
                proposals=[]
                def add(label,v):
                    if v and fingerprint(v) not in seen and len(proposals)<remaining:
                        seen.add(fingerprint(v));proposals.append((label,v))
                if no>=4 and no%3==1:
                    add("visible_under_eye_and_brow_hypothesis",visible_detail_trial(bv,defs,bm,extra_ref,trust,1))
                    add("observed_eye_curve_response",surface_proposal(bv,defs,bm,response,trust,"eyes"))
                elif no>=4 and no%3==2:
                    add("observed_nose_ridge_response",surface_proposal(bv,defs,bm,response,trust,"nose"))
                    add("bounded_material_and_iris",pixel_proposal(bv,defs,bm,extra_ref,bm.get("supplemental_observations"),.45,"material"))
                elif no>=4 and no%3==0:
                    add("observed_mouth_curve_response",surface_proposal(bv,defs,bm,response,trust,"mouth"))
                    add("visible_fringe_hypothesis",local_hair_proposal(bv,defs,no//3,(-1 if (no//3)%2 else 1),trust))
                elif i==0:
                    add("bounded_weakest_surface_response",surface_proposal(bv,defs,bm,response,trust,weakest if weakest!="contour" else None))
                    add("material_and_iris_only",pixel_proposal(bv,defs,bm,extra_ref,bm.get("supplemental_observations"),.80,"material"))
                else:
                    if i%3==1:
                        add("weakest_curve_response_"+weakest,surface_proposal(bv,defs,bm,response,trust,weakest if weakest!="contour" else None))
                        add("bounded_material_and_iris",pixel_proposal(bv,defs,bm,extra_ref,bm.get("supplemental_observations"),.50,"material"))
                    elif i%3==2:
                        add("multi_region_surface_response",surface_proposal(bv,defs,bm,response,trust))
                        add("visible_fringe_hypothesis",local_hair_proposal(bv,defs,i//3,1,trust))
                    else:
                        v=detail_proposal(bv,defs,bm,limit=3)
                        if v:
                            v={k:round(float(bv.get(k,defs[k]["default"])+np.clip(x-bv.get(k,defs[k]["default"]),-trust,trust)),6) if k in defs else x for k,x in v.items()}
                        add("segmented_surface_residual",v)
                        add("visible_fringe_alternate",local_hair_proposal(bv,defs,i//3,-1,trust))
                if not proposals:add("smaller_surface_response",surface_proposal(bv,defs,bm,response,trust*.45))
                if not proposals:add("eye_detail_material",pixel_proposal(bv,defs,bm,extra_ref,bm.get("supplemental_observations"),.35,"eyes"))
                if not proposals:add("opposite_fringe",local_hair_proposal(bv,defs,i//3,-1,trust*.65))
                jobspec=[]
                for label,v in proposals:
                    counter+=1;entry={"kind":label,"requested":v,"state":"started"};record["trials"].append(entry)
                    jobspec.append((entry,v,root/f"trial_{counter:03d}"))
                checkpoint()
                futures=[pool.submit(safe,v,folder) for _,v,folder in jobspec]
                candidates=[]
                for (entry,v,folder),future in zip(jobspec,futures):
                    c=future.result()
                    if "error" in c:entry.update(state="rejected",error=c["error"])
                    else:
                        entry.update(state="measured",metrics=compact_metrics(c["metric"]),actual=c["actual"],candidate_sha256=c["numeric"]["candidate_sha256"])
                        if admissible(c["metric"],bm):candidates.append((entry,c))
                    checkpoint()
                if candidates:
                    entry,c=max(candidates,key=lambda pair:objective(pair[1]["metric"]));bm,bv=keep(c);entry["selected"]=True
                for _,_,folder in jobspec:shutil.rmtree(folder,ignore_errors=True)
                record["best"]=compact_metrics(bm);record["objective_improvement"]=objective(bm)-start
                result["best_params_internal"]={"values":bv};result["best"]=compact_metrics(bm)
                stale=stale+1 if objective(bm)-start<.001 else 0
                result["consecutive_ineffective_rounds"]=stale;checkpoint()
                print(f"round {no}: boundary={bm['score']:.4f} appearance={bm['appearance']['score']:.4f} objective={objective(bm):.4f} stale={stale}",flush=True)
                if bm["target_met"] and bm["appearance"]["score"]>=TARGET and not bm["appearance"]["unobservable_groups"]:
                    result["stop_reason"]="proxy_target_reached";break
                if stale>=2:
                    result["stop_reason"]="two_ineffective_rounds";break
            result.setdefault("stop_reason","authorized_round_limit" if result["cumulative_rounds"]>=auth["max_rounds"] else "requested_round_limit")
        # Real artifact validation and independent final rendering.
        call([sys.executable,NUMERIC/"audit_glb.py",out/"best.glb","--report",out/"structural.json"],out/"audit.log")
        call(["blender","-b","-t",4,"--python-exit-code","1","-P",ROOT/"render_front_glb.py","--",out/"best.glb",out/"front_no_hair.png","--hide-hair","--samples","64","--weight-report",out/"blender_weights.json"],out/"final_bald.log")
        call(["blender","-b","-t",4,"--python-exit-code","1","-P",ROOT/"render_front_glb.py","--",out/"best.glb",out/"front_actual_glb.png","--samples","64","--threads","4"],out/"final_hair.log")
        final=shape_diagnostics(ref,out/"front_no_hair.png",compare_front(rp,read_front(out/"front_no_hair.png")),rp,rd)
        final["appearance"]=appearance_metric(ref,out/"front_actual_glb.png",rp,final["alignment"],rd,detailed=True)
        write(out/"final_metrics.json",final);result["final"]=compact_metrics(final)
        result["candidate_sha256"]=digest(out/"best.glb");result["files"]={n:{"sha256":digest(out/n),"size_bytes":(out/n).stat().st_size} for n in ("best.glb","front_no_hair.png","front_actual_glb.png","final_metrics.json","structural.json","blender_weights.json")}
        result["target_met"]=bool(final["target_met"] and final["appearance"]["score"]>=TARGET and not final["appearance"]["unobservable_groups"]);result["state"]="appearance_review_required";return result
    except Exception as e:
        result["state"]="failed";result["error"]=str(e);raise
    finally:
        result["source_unchanged"]=digest(source)==sh;result["base_unchanged"]=digest(base)==bh
        if not result["source_unchanged"] or not result["base_unchanged"]:result["state"]="protection_failure"
        write(out/"summary.json",result)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("image",type=Path);p.add_argument("--base",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    p.add_argument("--rounds",type=int,default=10);p.add_argument("--per-round",type=int,default=3);p.add_argument("--jobs",type=int,default=2)
    a=p.parse_args();r=run(a.image,a.base,a.output,a.rounds,a.per_round,a.jobs);print(json.dumps({k:v for k,v in r.items() if k!="rounds"},ensure_ascii=False,indent=2))
