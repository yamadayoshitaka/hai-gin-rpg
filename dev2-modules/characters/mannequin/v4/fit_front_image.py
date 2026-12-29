#!/usr/bin/env python3
"""Image-only frontal mannequin adaptation. R12+ numeric common GLB is installation data.
No textures are transferred during the geometric fit. Never approves or overwrites a master.
"""
import argparse, concurrent.futures, hashlib, json, os, shutil, subprocess, sys
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageOps, ImageDraw
from intake_front_image import intake
from front_metric_v4 import read_front, compare_front, overlay, TARGET, dense_boundary_metrics, pixel_edge_diagnostics, read_dense
from landmarks_v4 import LandmarkFailure
import hairline_v4
import precise_face_features
from appearance_metric_v4 import appearance_metric, color_proposal
from regression_history import load_prior

ROOT=Path(__file__).resolve().parent
NUMERIC=ROOT/"numeric"
# Only image-visible face controls; depth-only, hair, cosmetics and body are excluded.
AXES={
 "eyes":tuple(f"eye_{x}_{s}" for x in ("upper_open","lower_open","inner_width","outer_width","outer_tilt") for s in ("L","R")),
 "nose":("nose_root_height","nose_root_width","nose_mid_height","nose_mid_width","nose_lower_height","nose_lower_width","nose_ala_width","nose_nostril_L","nose_nostril_R","nose_columella"),
 "mouth":("mouth_width","mouth_upper_shape","mouth_lower_shape","mouth_cupids_bow","mouth_corner_height","mouth_philtrum_height","mouth_seam_height","mouth_seal_upper","mouth_seal_lower","mouth_corner_L","mouth_corner_R","mouth_upper_peak_L","mouth_upper_peak_R"),
 "contour":("face_cheek_width","face_jaw_width","face_chin_width","face_jaw_curve","face_chin_height","face_chin_roundness")}
# Additional R14 cage/globe controls are optional: legacy numeric GLBs
# must not be rejected merely because they predate these shape keys.
REQUIRED_AXES={group:tuple(keys) for group,keys in AXES.items()}
AXES={**AXES,
      "eyes":AXES["eyes"]+tuple("cage_eye_"+side+"_"+part
          for side in ("L","R") for part in ("inner_tip","outer_tip","upper_curve","lower_curve"))
          +tuple("globe_"+side+"_"+part for side in ("L","R")
                 for part in ("radius","offset_x","offset_z"))
          +tuple("lid_"+side+"_"+part for side in "LR" for part in ("upper_arch","lower_arch","inner_corner","outer_corner","upper_rim_depth")),
      "nose":AXES["nose"]+("cage_nose_bridge_width","cage_nose_tip_height","cage_nose_ala_width","precision_nose_bridge_width","precision_nose_tip_width","precision_nose_ala_L_splay","precision_nose_ala_R_splay"),
      "mouth":AXES["mouth"]+("cage_mouth_corner_L","cage_mouth_corner_R",
                            "cage_mouth_upper_curve","cage_mouth_lower_curve","precision_lip_upper_L_border","precision_lip_upper_R_border","precision_lip_lower_L_border","precision_lip_lower_R_border"),
      "contour":AXES["contour"]+("cage_lower_face_chin_length","cage_lower_face_jaw_width","precision_jaw_L_angle","precision_jaw_R_angle","precision_chin_center_round")}
HAIRLINE=("hairline_height","hairline_temple_L","hairline_temple_R")
PIXEL_AXES={
 "eyes":tuple(f"iris_{x}_{side}" for side in "LR" for x in ("scale","light","red","green","blue"))+tuple(f"lash_{a}_{side}_{b}" for side in "LR" for a in ("upper","lower") for b in ("length","thickness","curl","fan"))+tuple("appearance_lash_"+x for x in ("red","green","blue","roughness")),
 "mouth":tuple("appearance_lip_"+x for x in ("red","green","blue")),
 "skin":tuple("appearance_skin_"+x for x in ("red","green","blue","roughness","contrast")),
 "brows":tuple(f"brow_{side}_{x}" for side in "LR" for x in ("height","width","arch","tilt","horizontal","thickness"))+tuple("appearance_brow_"+x for x in ("red","green","blue","roughness")),
 "hair":("hair_part_offset","hair_crown_volume","hair_crown_length","hair_crown_sweep","hair_back_length","hair_back_sweep","hair_fringe_L_length","hair_fringe_R_length","hair_fringe_L_sweep","hair_fringe_R_sweep","hair_side_L_length","hair_side_R_length","hair_side_L_sweep","hair_side_R_sweep","hair_temple_L_length","hair_temple_R_length","hair_color_light")+tuple("appearance_hair_"+x for x in ("red","green","blue","roughness","contrast"))}
def joint_score(metric):
    if "appearance" not in metric:return metric["score"]
    return .5*metric["score"]+.5*metric["appearance"]["score"]
def search_goal(metric):
    ap=metric.get("appearance")
    return bool(metric["target_met"] and ap is not None and not ap["unobservable_groups"] and ap["score"]>=TARGET)
def accept(candidate,current):
    # Do not buy pixel agreement by destroying the currently fitted face.
    return (rank(candidate)>rank(current) and candidate["score"]>=current["score"]-.005
            and candidate["worst_point_error"]<=max(.10,current["worst_point_error"]+.005))


def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()

def write(path,obj):
    path=Path(path); tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(path)

def call(command,log):
    with Path(log).open("w",encoding="utf-8") as f:
        subprocess.run([str(x) for x in command],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=300)

def fingerprint(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"))

def proposals(best,defs,axis,step,seen):
    spec=defs[axis]; value=best.get(axis,float(spec["default"]))
    for s in (-1,1):
        scaled_step=step*(float(spec["max"])-float(spec["min"]))/2.0
        val=round(max(spec["min"],min(spec["max"],value+s*scaled_step)),6)
        if val==value:continue
        p=dict(best);p[axis]=val;key=fingerprint(p)
        if key not in seen:
            seen.add(key);yield p

def shape_diagnostics(reference, rendered, metric, reference_points=None, reference_dense=None):
    dense=dense_boundary_metrics(reference,rendered,metric["alignment"],reference_dense)
    groups={"eyes":("left_eye","right_eye"),"nose":("nose",),"mouth":("outer_lip","inner_lip"),"contour":("jaw",)}
    for group,names in groups.items():
        for name in names:
            d=dense["regions"][name]
            parts=[max(0.,1.-d["boundary_mean_error_ipd"]),max(0.,1.-d["turn_angle_error"])]
            if "area_agreement" in d:
                parts.append(d["area_agreement"] if d["area_agreement"] is not None else 0.)
            metric["region_scores"][group]=min(metric["region_scores"][group],*parts)
    metric["landmark_only_score"]=metric["score"]
    metric["score"]=min(metric["region_scores"].values())
    metric["target_met"]=bool(metric["target_met"] and metric["score"]>=TARGET)
    metric["dense_boundary"]=dense
    reference_points=read_front(reference) if reference_points is None else reference_points
    metric["pixel_edges"]=pixel_edge_diagnostics(reference,rendered,reference_points,metric)
    metric["method"]="landmark and dense boundary proxy; not appearance approval"
    return metric

def rank(metric):
    edges=metric.get("pixel_edges",{}).get("regions",{})
    measured=[v["symmetric_edge_error_ipd"] for v in edges.values() if v["state"]=="measured"]
    edge_rank=-max(measured) if len(measured)==4 else -float("inf")
    regional=tuple(sorted(float(v) for v in metric["region_scores"].values())) if "region_scores" in metric else (float(metric["score"]),)
    if "appearance" in metric:return (search_goal(metric),joint_score(metric),min(metric["score"],metric["appearance"]["score"]),metric["score"],-metric["worst_point_error"])
    return (bool(metric["target_met"]),metric["score"],regional,edge_rank,-metric["worst_point_error"],-metric["landmark_mean"],-metric.get("supplemental_features",{}).get("mean_error_ipd",float("inf")))

DETAIL_GROUP={"目":"eyes","鼻":"nose","口":"mouth","眉":"brows"}
def detail_proposal(best,defs,metric,limit=6):
    """Observed 2D landmark residual -> bounded local proposal, not a fit.
    Hidden-depth axes have no signed observation and are never inferred here.
    Every hypothesis still requires full actual GLB rendering and ranking.
    """
    local=metric.get("dense_boundary",{}).get("local_residual_ipd",{})
    proposals=[]
    for key,spec in defs.items():
        o=spec.get("dense_observation")
        if not o or not key.startswith("detail_"):continue
        # Brow landmarks can be inferred under hair; avoid treating them as
        # measured skin. Pixel-search remains available with actual renders.
        if spec.get("group")=="眉":continue
        if not all(str(i) in local for i in o["ids"]):continue
        effect=float(o["signed_effect_ipd"])
        if abs(effect)<1e-5:continue
        residual=float(np.mean([local[str(i)][o["axis"]] for i in o["ids"]]))
        if abs(residual)<.004:continue
        old=best.get(key,float(spec["default"]))
        val=round(float(np.clip(old+np.clip(.60*residual/effect,-.70,.70),spec["min"],spec["max"])),6)
        if abs(val-old)<.08:continue
        proposals.append((abs(residual),key,val,set(o["ids"])))
    out=dict(best);used=set();count=0
    for _,key,val,ids in sorted(proposals,key=lambda x:(-x[0],x[1])):
        if ids&used:continue
        out[key]=val;used.update(ids);count+=1
        if count>=limit:break
    return out if count else None

def choose_batch(best,defs,metric,step,seen,offset,limit):
    """Round-robin within each region; put the weakest region first."""
    pixel=metric.get("appearance",{}).get("group_scores",{})
    available={k:tuple(AXES.get(k,()))+tuple(PIXEL_AXES.get(k,()) if k in pixel else ()) for k in set(AXES)|set(pixel)}
    for key,spec in defs.items():
        if key.startswith("detail_") and spec.get("group") in DETAIL_GROUP:
            g=DETAIL_GROUP[spec["group"]];available[g]=available.get(g,())+(key,)
    available={k:tuple(sorted(v,key=lambda a:0 if a.startswith("detail_") else 1 if a.startswith(("lid_","precision_")) else 2)) for k,v in available.items()}
    costs={k:min(metric["region_scores"].get(k,1.),pixel.get(k,1.)) for k in available}
    groups=sorted(available,key=lambda k:(costs[k],k))

    weak=[g for g in groups if costs[g]<TARGET]
    if weak:groups=weak
    # Interleave regions instead of starving an otherwise-good part.
    axes=[available[g][i] for i in range(max(map(len,available.values()))) for g in groups if i<len(available[g]) and available[g][i] in defs]
    if not axes:return []
    for i in range(len(axes)):
        axis=axes[(offset+i)%len(axes)]
        p=list(proposals(best,defs,axis,step,seen))
        if p:
            for unused in p[limit:]:seen.discard(fingerprint(unused))
            return [(axis,x) for x in p[:limit]]
    return []


def geometric_seed(ref,metric,defs):
    """Coarse bounded width/height correction from actual aligned baseline landmarks.
    Candidate is always independently rendered and scored; the sensitivity is an
    initial proposal only, not an assumed measured improvement.
    """
    a={k:np.asarray(v) for k,v in ref.items()}
    b={k:np.asarray(v) for k,v in metric["aligned_render"].items()}
    left=(a["left_eye_inner"]+a["left_eye_outer"])/2
    right=(a["right_eye_inner"]+a["right_eye_outer"])/2
    ipd=float(np.linalg.norm(right-left));x=(right-left)/ipd;y=np.array([-x[1],x[0]])
    def span(p,l,r):return float((p[r]-p[l])@x)/ipd
    vals={}
    for k,l,r in (("face_cheek_width","cheek_left","cheek_right"),("face_jaw_width","jaw_left","jaw_right"),("face_chin_width","chin_left","chin_right"),("mouth_width","mouth_left","mouth_right"),("nose_ala_width","nose_left","nose_right")):
        change=span(a,l,r)-span(b,l,r)
        if abs(change)>.025:vals[k]=float(np.clip(change/.20,-.95,.95))
    change=float((b["chin"]-a["chin"])@y)/ipd
    if abs(change)>.025:vals["face_chin_height"]=float(np.clip(change/.15,-.8,.8))
    return {k:round(float(np.clip(v,defs[k]["min"],defs[k]["max"])),6) for k,v in vals.items() if k in defs}

def run(source,base,out,rounds=5,per_round=16,jobs=2,diagnostic=False):
    if not 1<=rounds<=5 or not 1<=per_round<=100 or not 1<=jobs<=2:
        raise ValueError("bounds: rounds 1..5, candidates/round 1..100, workers 1..2")
    source,base,out=map(lambda p:Path(p).resolve(),(source,base,out))
    if not base.is_file() or base.suffix.lower()!=".glb":raise ValueError("Install numeric common GLB first")
    # Each batch gets an isolated output directory; do not overwrite prior evidence.
    orig_hash=digest(base);source_hash=digest(source)
    prior=load_prior(source_hash,orig_hash)
    prior_count=prior["cumulative_rounds"] if prior else 0
    rounds=min(rounds,5-prior_count)
    if rounds<1:raise ValueError("No cumulative scored rounds remaining")
    out.mkdir(parents=True,exist_ok=False)
    result={"state":"running","approved":False,"target":TARGET,"target_met":False,
            "score":None,"round_limit":rounds,"candidate_limit_per_round":per_round,
            "base_sha256":orig_hash,"source_sha256":source_hash,"prior_rounds":prior_count,"rounds":prior["rounds"] if prior else [],
            "hairline":{"state":"not_measured","available_controls":[]},
            "scope":"frontal 2D projection only; hidden depth/texture/hair not approved"}
    try:
        info=intake(source,out/"input");ref=Path(info["reference_image"])
        sys.path.insert(0,str(NUMERIC))
        from audit_anatomy_glb_v4 import glb
        doc,_=glb(base);defs=dict(doc.get("extras",{}).get("v4_numeric_schema",{}).get("controls",{}))
        if not defs:raise ValueError("Missing embedded numeric morph schema")
        detailed=doc.get("extras",{}).get("v4_numeric_schema",{}).get("compatibility_extension")=="face-controls-v4-dense"
        face_keys={k for keys in AXES.values() for k in keys}
        allowed={k:d for k,d in defs.items() if k in face_keys and d.get("type")=="morph"}
        result["control_coverage"]={group:{"supported":[k for k in keys if k in allowed],"missing":[k for k in keys if k not in allowed]} for group,keys in AXES.items()}
        for group,keys in AXES.items():
            for k in keys:
                if k not in allowed:continue
                d=allowed[k]
                bounds=[float(d[x]) for x in ("min","default","max")]
                if not np.isfinite(bounds).all() or not bounds[0]<=bounds[1]<=bounds[2] or bounds[0]==bounds[2]:
                    raise ValueError(f"Invalid numeric control range: {k}")
            if any(k not in allowed for k in REQUIRED_AXES[group]):
                result["state"]="blocked_missing_morph_controls"
                return result
        result["hairline"]["available_controls"]=[k for k in HAIRLINE if k in defs]
        allowed.update({k:v for k,v in defs.items() if k.startswith("detail_") and v.get("type")=="morph" and v.get("group") in DETAIL_GROUP})
        result["numeric_control_count"]=len(defs)
        result["detail_control_count"]=sum(k.startswith("detail_") for k in allowed)
        from appearance_materials import specs
        added=specs(doc);defs.update(added)
        result["appearance_parameter_count"]=len(added)
        allowed.update({k:d for k,d in defs.items() if k in {a for g in PIXEL_AXES.values() for a in g}})

        result["supplemental_controls"]={g:[k for k,d in defs.items() if d.get("group")==g] for g in ("頭部","眉","耳","首","瞳","まつ毛","髪")}
        result["unobserved_controls_policy"]="Occluded ears/neck, hidden depth, pupil diameter and exact hair/lash density remain at installed defaults unless independently observable."
        result["hairline"]["reason"]="Bald scoring cannot validate the hairline. Separate observed-hairline detector/calibration required."
        del doc,_
        try:
            ref_pts=read_front(ref)
            ref_dense=read_dense(ref)
        except LandmarkFailure as e:
            ref_pts=None;ref_dense=None;result["detector_error"]=str(e)
            if not diagnostic or "mediapipe is required" not in str(e).lower():
                result["state"]="blocked_reference_detection";return result
        try:
            extra_ref=precise_face_features.observe(ref) if ref_pts is not None else None
        except LandmarkFailure as exc:
            extra_ref=None
            result["supplemental_feature_detection"]=str(exc)
        hair_ref=hairline_v4.observe(ref,ref_pts) if ref_pts is not None else {"state":"unobservable","reason":"No valid precise face landmarks"}
        result["hairline"].update(reference=hair_ref,state=hair_ref["state"],reason=hair_ref.get("reason"))
        hair_enabled=hair_ref["state"]=="visible_boundary_measured" and len(result["hairline"]["available_controls"])==3
        def hair_render(glb,folder,tag):
            path=folder/(tag+".png")
            call(["blender","-b","-t","2","--python-exit-code","1","-P", ROOT/"render_front_glb.py","--",glb,path,"--samples","16","--threads","2"],folder/(tag+".log"))
            return hairline_v4.compare(hair_ref,hairline_v4.observe(path))
        def evaluate(values,folder,score=True):
            folder.mkdir()
            write(folder/"params.internal.json",{"values":values})
            # Apply to real existing GLB morph parameters. Safety guards report actual values,
            # not requested values, and adjust combined shape or reject unsafe mouth/teeth.
            call([sys.executable,NUMERIC/"apply_numeric.py",base,folder/"params.internal.json",
                  folder/"candidate.glb",folder/"numeric.json"],folder/"apply.log")
            call(["blender","-b","-t",str(max(1,4//jobs)),"--python-exit-code","1","-P",
                  ROOT/"render_front_glb.py","--",folder/"candidate.glb",folder/"bald.png",
                  "--hide-hair","--samples","64","--threads",str(max(1,4//jobs))],folder/"render.log")
            report=json.loads((folder/"numeric.json").read_text())
            metrics=shape_diagnostics(ref,folder/"bald.png",compare_front(ref_pts,read_front(folder/"bald.png")),ref_pts,ref_dense) if score else None
            if metrics:
                call(["blender","-b","-t",str(max(1,4//jobs)),"--python-exit-code","1","-P",ROOT/"render_front_glb.py","--",folder/"candidate.glb",folder/"actual.png","--samples","64","--threads",str(max(1,4//jobs))],folder/"actual.log")
                metrics["appearance"]=appearance_metric(ref,folder/"actual.png",ref_pts,metrics["alignment"],ref_dense,detailed=detailed)
                metrics["joint_search_score"]=joint_score(metrics)
                if extra_ref is not None:
                    try:
                        extra=precise_face_features.observe(folder/"bald.png")
                        metrics["supplemental_features"]=precise_face_features.compare(extra_ref,extra)
                        metrics["supplemental_observations"]=extra
                    except LandmarkFailure as e:
                        metrics["supplemental_features"]={"state":"unobservable","reason":str(e)}
                write(folder/"metrics.json",metrics)
            return {"values":values,"actual":{k:report["applied_values"][k] for k in values},
                    "metric":metrics,"folder":folder}
        def keep(candidate):
            folder=candidate["folder"]
            for name,dest in (("candidate.glb","best.glb"),("bald.png","best_bald.png"),("actual.png","best_actual.png"),("numeric.json","best_numeric.json"),("params.internal.json","best_params.internal.json"),("metrics.json","best_metrics.json")):
                if (folder/name).is_file():shutil.copy2(folder/name,out/dest)
            return candidate["metric"]
        # Recovered classical estimates are merely starting values, never accepted as evidence.
        seed={}
        try:
            call([sys.executable,NUMERIC/"seed_from_image.py",ref,base,out/"seed"],out/"seed.log")
            proposed=json.loads((out/"seed/profile.json").read_text())["values"]
            seed={k:float(v) for k,v in proposed.items() if k in allowed}
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            result["seed_warning"]=str(e)
        if ref_pts is None:
            if not seed:result["state"]="blocked_no_reliable_seed";return result
            with TemporaryDirectory(dir=out) as td:
                draft=evaluate(seed,Path(td)/"diagnostic",False);keep(draft)
            result["state"]="diagnostic_only_no_landmark_score"
        else:
            seen={fingerprint({})};best_values={}; best_metric=None
            with TemporaryDirectory(dir=out) as td:
                tmp=Path(td);counter=0
                def task(params):
                    nonlocal counter
                    counter+=1
                    return (params,tmp/f"candidate_{counter:04}")
                def safe(job):
                    values,folder=job
                    try:return evaluate(values,folder)
                    except (LandmarkFailure,ValueError,OSError,subprocess.SubprocessError) as e:
                        return {"values":values,"folder":folder,"error":str(e)}
                # Baseline consumes one slot in round 1.
                initial=safe(task(prior["best_values"] if prior else {}))
                if "error" in initial:
                    result["state"]="blocked_baseline_detection";result["baseline_error"]=initial["error"];return result
                best_metric=keep(initial);best_values=initial["actual"];geometry_seed=geometric_seed(ref_pts,best_metric,allowed)
                supplemental_seed=precise_face_features.propose(extra_ref,best_metric["supplemental_observations"],defs) if extra_ref is not None and "supplemental_observations" in best_metric else {}
                result["supplemental_seed_controls"]=list(supplemental_seed)
                shutil.copy2(out/"best_bald.png",out/"baseline_bald.png")
                shutil.rmtree(initial["folder"])
                result["baseline_score"]=best_metric["score"]
                result["baseline_appearance_score"]=best_metric["appearance"]["score"]
                result["baseline_joint_search_score"]=joint_score(best_metric)
                for completed in result["rounds"]:
                    for t in completed["trials"]:
                        if isinstance(t.get("requested"),dict):seen.add(fingerprint(t["requested"]))
                seen.add(fingerprint(best_values))
                with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
                    for local_r in range(rounds):
                        r=prior_count+local_r
                        record={"round":r+1,"trials":[]};result["rounds"].append(record)
                        used=1 if local_r==0 else 0
                        if local_r==0:record["trials"].append({"kind":"resume_baseline" if prior else "baseline","score":best_metric["score"],"appearance":best_metric["appearance"]["score"],"joint_search_score":joint_score(best_metric),"actual":best_values})
                        step=.60*(.65**r);offset=r*2
                        face_limit=per_round-2 if hair_enabled and local_r==rounds-1 and per_round>=4 else per_round
                        while used<face_limit and not search_goal(best_metric):
                            proposal=color_proposal(best_metric,best_values,allowed) if used==1 and local_r==0 else None
                            local_proposal=detail_proposal(best_values,allowed,best_metric) if used==(1 if local_r==0 else 0) else None
                            if local_proposal and fingerprint(local_proposal) not in seen:
                                seen.add(fingerprint(local_proposal));batch=[("segmented_surface_residual_seed",local_proposal)]
                            elif proposal and fingerprint(proposal) not in seen and prior:
                                seen.add(fingerprint(proposal));batch=[("pixel_color_seed",proposal)]
                            elif r==0 and used==1 and geometry_seed and fingerprint(geometry_seed) not in seen:
                                seen.add(fingerprint(geometry_seed));batch=[("geometry_seed",geometry_seed)]
                            elif r==0 and used==2 and (proposal:=color_proposal(best_metric,best_values,allowed)) and fingerprint(proposal) not in seen:
                                seen.add(fingerprint(proposal));batch=[("pixel_color_seed",proposal)]
                            elif r==0 and used==2 and supplemental_seed and fingerprint(supplemental_seed) not in seen:
                                seen.add(fingerprint(supplemental_seed));batch=[("supplemental_image_seed",supplemental_seed)]
                            elif r==0 and used in (2,3) and seed and fingerprint(seed) not in seen:
                                seen.add(fingerprint(seed));batch=[("image_seed",seed)]
                            else:
                                batch=choose_batch(best_values,allowed,best_metric,step,seen,offset,min(jobs,face_limit-used));offset+=1
                            if not batch:break
                            candidates=list(pool.map(safe,[task(p) for _,p in batch]));used+=len(candidates)
                            for (axis,_),c in zip(batch,candidates):
                                entry={"axis":axis,"requested":c["values"]}
                                if "error" in c:entry["error"]=c["error"]
                                else:
                                    entry.update(score=c["metric"]["score"],actual=c["actual"],region_scores=c["metric"]["region_scores"],pixel_edges=c["metric"]["pixel_edges"],appearance=c["metric"]["appearance"],joint_search_score=joint_score(c["metric"]))
                                    if accept(c["metric"],best_metric):
                                        best_metric=keep(c);best_values=c["actual"];entry["improved"]=True
                                record["trials"].append(entry);shutil.rmtree(c["folder"],ignore_errors=True)
                            write(out/"progress.json",result)
                        if hair_enabled and used<per_round and (local_r==rounds-1 or search_goal(best_metric)):
                            try:
                                hair_best=hair_render(out/"best.glb",out,"hairline_best")
                                result["hairline"]["measurement"]=hair_best
                                result["hairline"]["state"]=hair_best["state"]
                                if hair_best["state"]=="measured_visible_boundary":
                                    hp=hairline_v4.candidate_proposals(best_values,defs,step,seen,hair_best)
                                    for _,unused in hp[per_round-used:]:seen.discard(fingerprint(unused))
                                    for axis,p in hp[:per_round-used]:
                                        c=safe(task(p));used+=1
                                        e={"axis":axis,"requested":p,"kind":"hairline"}
                                        if "error" in c:e["error"]=c["error"]
                                        else:
                                            hm=hair_render(c["folder"]/"candidate.glb",c["folder"],"hairline")
                                            e.update(score=c["metric"]["score"],hairline=hm,actual=c["actual"])
                                            if (hm["state"]=="measured_visible_boundary" and hm["error_ipd"]<hair_best["error_ipd"] and c["metric"]["score"]>=best_metric["score"] and c["metric"]["worst_point_error"]<=best_metric["worst_point_error"] and accept(c["metric"],best_metric)):
                                                best_metric=keep(c);best_values=c["actual"];hair_best=hm;e["improved"]=True
                                                shutil.copy2(c["folder"]/"hairline.png",out/"hairline_best.png")
                                        record["trials"].append(e);shutil.rmtree(c["folder"],ignore_errors=True)
                                    result["hairline"]["measurement"]=hair_best
                            except (LandmarkFailure,ValueError,OSError,subprocess.SubprocessError) as exc:
                                result["hairline"]["error"]=str(exc)
                        record["best_score"]=best_metric["score"];record["best_appearance_score"]=best_metric["appearance"]["score"];record["best_joint_search_score"]=joint_score(best_metric)
                        result["best_params_internal"]={"values":best_values};result["cumulative_rounds"]=len(result["rounds"]);write(out/"progress.json",result)
                        if search_goal(best_metric) and (not hair_enabled or local_r==rounds-1):break
            result["search_best_boundary_proxy_score"]=best_metric["score"]
            result["search_best_score"]=best_metric["score"];result["search_best_appearance_score"]=best_metric["appearance"]["score"];result["search_best_joint_score"]=joint_score(best_metric)
            result.update(score=best_metric["score"],target_met=best_metric["target_met"],
                          state="target_met_review_only" if best_metric["target_met"] else "bounded_target_not_met")
            overlay(ref,out/"best_bald.png",ref_pts,best_metric,out/"aligned_overlay.png")
        # Audit actual artifact, not profile, before handoff. Hairline still unverified.
        call([sys.executable,NUMERIC/"audit_glb.py",out/"best.glb","--report",out/"structural.json"],out/"audit.log")
        result["structural_audit"]="passed_internal"
        # Final high quality actual GLB render, same camera. Diagnostic and metric stay separate.
        call(["blender","-b","-t","4","--python-exit-code","1","-P",ROOT/"render_front_glb.py",
              "--",out/"best.glb",out/"front_no_hair.png","--hide-hair","--samples","64","--weight-report",out/"blender_weights.json"],out/"final_render.log")
        if ref_pts is not None:
            final=shape_diagnostics(ref,out/"front_no_hair.png",compare_front(ref_pts,read_front(out/"front_no_hair.png")),ref_pts,ref_dense)
            if extra_ref is not None:
                try:final["supplemental_features"]=precise_face_features.compare(extra_ref,precise_face_features.observe(out/"front_no_hair.png"))
                except LandmarkFailure as e:final["supplemental_features"]={"state":"unobservable","reason":str(e)}
            write(out/"final_metrics.json",final)
            result.update(score=final["score"],target_met=final["target_met"],
                          state="target_met_review_only" if final["target_met"] else "bounded_target_not_met")
            # Landmark agreement is not an appearance approval. Fail closed until independent
            # contour, material and exported-artifact visual checks are implemented and validated.
            result["landmark_target_met"]=bool(final["landmark_only_score"]>=TARGET and final["worst_point_error"]<=.10)
            result["landmark_score"]=final["landmark_only_score"]
            result["boundary_proxy_score"]=final["score"]
            result["boundary_proxy_target_met"]=bool(final["target_met"])
            result["search_final_proxy_delta"]=final["score"]-result["search_best_boundary_proxy_score"]
            result["score"]=None
            result["appearance_score"]=None
            result["appearance_gate"]="not_validated"
            result["target_met"]=False
            result["state"]="appearance_validation_required"
            overlay(ref,out/"front_no_hair.png",ref_pts,final,out/"aligned_overlay.png")
        # Independent, unblended evidence from the exact output GLB with hair visible.
        call(["blender","-b","-t","4","--python-exit-code","1","-P",ROOT/"render_front_glb.py","--",out/"best.glb",out/"front_actual_glb.png","--samples","64","--threads","4"],out/"actual_render.log")
        if ref_pts is not None:
            final["appearance"]=appearance_metric(ref,out/"front_actual_glb.png",ref_pts,final["alignment"],ref_dense,detailed=detailed)
            final["joint_search_score"]=joint_score(final)
            result["appearance_proxy_score"]=final["appearance"]["score"]
            result["appearance_proxy_regions"]=final["appearance"]["group_scores"]
            result["appearance_gate"]="pixel_proxy_measured_not_calibrated"
            result["appearance_search_target_met"]=search_goal(final)
            result["state"]="appearance_review_required"
            write(out/"final_metrics.json",final)
        canvas=Image.new("RGB",(1200,640),"#20262d");draw=ImageDraw.Draw(canvas)
        for i,(path,label) in enumerate(((ref,"REFERENCE"),(out/"front_no_hair.png","ACTUAL GLB / BALD"))):
            im=ImageOps.contain(Image.open(path).convert("RGB"),(590,600))
            canvas.paste(im,(i*600+(600-im.width)//2,32+(600-im.height)//2));draw.text((i*600+10,8),label,fill="white")
        canvas.save(out/"reference_vs_bald.png")
        canvas=Image.new("RGB",(1200,640),"#20262d");draw=ImageDraw.Draw(canvas)
        for i,(path,label) in enumerate(((ref,"REFERENCE"),(out/"front_actual_glb.png","ACTUAL GLB / WITH HAIR"))):
            with Image.open(path) as src:
                im=ImageOps.contain(src.convert("RGB"),(590,600))
            canvas.paste(im,(i*600+(600-im.width)//2,32+(600-im.height)//2));draw.text((i*600+10,8),label,fill="white")
        canvas.save(out/"reference_vs_actual_glb.png")
        result["candidate_sha256"]=digest(out/"best.glb")
        result["evidence_manifest"]={name:{"sha256":digest(out/name),"bytes":(out/name).stat().st_size} for name in ("best.glb","front_actual_glb.png","front_no_hair.png","reference_vs_bald.png","reference_vs_actual_glb.png","aligned_overlay.png","final_metrics.json","structural.json") if (out/name).is_file()}
        write(out/"evidence_manifest.json",{"candidate_sha256":result["candidate_sha256"],"source_sha256":source_hash,"base_sha256":orig_hash,"files":result["evidence_manifest"],"approved":False})
        return result
    except Exception as e:
        result["state"]="failed";result["error"]=str(e);result["target_met"]=False;raise
    finally:
        result["base_unchanged"]=digest(base)==orig_hash
        result["source_unchanged"]=digest(source)==source_hash
        if not result["base_unchanged"] or not result["source_unchanged"]:
            result["state"]="protection_failure";result["target_met"]=False
        write(out/"summary.json",result)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("image");p.add_argument("--base",default=os.environ.get("V4_COMMON_GLB",str(ROOT/"common.glb")))
    p.add_argument("--output",default=None,help="New job directory; defaults to a timestamped folder")
    p.add_argument("--rounds",type=int,default=5);p.add_argument("--per-round",type=int,default=16)
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--diagnostic-preview",action="store_true",help="Produce unscored preview if landmark detector unavailable")
    a=p.parse_args()
    from datetime import datetime,timezone
    output=a.output or ("front-fit-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    r=run(a.image,a.base,output,a.rounds,a.per_round,a.jobs,a.diagnostic_preview)
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["target_met"] else 3
if __name__=="__main__":raise SystemExit(main())


