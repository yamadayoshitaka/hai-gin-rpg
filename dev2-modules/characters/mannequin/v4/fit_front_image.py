#!/usr/bin/env python3
"""Image-only frontal mannequin adaptation. R12+ numeric common GLB is installation data.
No textures are transferred during the geometric fit. Never approves or overwrites a master.
"""
import argparse, concurrent.futures, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageOps, ImageDraw
from intake_front_image import intake
from front_metric_v4 import read_front, compare_front, overlay, TARGET
from landmarks_v4 import LandmarkFailure

ROOT=Path(__file__).resolve().parent
NUMERIC=ROOT/"numeric"
# Only image-visible face controls; depth-only, hair, cosmetics and body are excluded.
AXES={
 "eyes":tuple(f"eye_{x}_{s}" for x in ("upper_open","lower_open","inner_width","outer_width","outer_tilt") for s in ("L","R")),
 "nose":("nose_root_height","nose_root_width","nose_mid_height","nose_mid_width","nose_lower_height","nose_lower_width","nose_ala_width","nose_nostril_L","nose_nostril_R","nose_columella"),
 "mouth":("mouth_width","mouth_upper_shape","mouth_lower_shape","mouth_cupids_bow","mouth_corner_height","mouth_philtrum_height","mouth_seam_height","mouth_seal_upper","mouth_seal_lower","mouth_corner_L","mouth_corner_R","mouth_upper_peak_L","mouth_upper_peak_R"),
 "contour":("face_cheek_width","face_jaw_width","face_chin_width","face_jaw_curve","face_chin_height","face_chin_roundness")}
HAIRLINE=("hairline_height","hairline_temple_L","hairline_temple_R")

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
        val=round(max(spec["min"],min(spec["max"],value+s*step)),6)
        if val==value:continue
        p=dict(best);p[axis]=val;key=fingerprint(p)
        if key not in seen:
            seen.add(key);yield p

def rank(metric):
    return (metric["score"],-metric["worst_point_error"],-metric["landmark_mean"])

def choose_batch(best,defs,metric,step,seen,offset,limit):
    """Round-robin within each region; put the weakest region first."""
    groups=sorted(AXES,key=lambda k:metric["region_scores"][k])
    # Interleave regions instead of starving an otherwise-good part.
    axes=[AXES[g][i] for i in range(max(map(len,AXES.values()))) for g in groups if i<len(AXES[g]) and AXES[g][i] in defs]
    if not axes:return []
    for i in range(len(axes)):
        axis=axes[(offset+i)%len(axes)]
        p=list(proposals(best,defs,axis,step,seen))
        if p:
            for unused in p[limit:]:seen.discard(fingerprint(unused))
            return [(axis,x) for x in p[:limit]]
    return []

def run(source,base,out,rounds=5,per_round=16,jobs=2,diagnostic=False):
    if not 1<=rounds<=5 or not 1<=per_round<=100 or not 1<=jobs<=2:
        raise ValueError("bounds: rounds 1..5, candidates/round 1..100, workers 1..2")
    source,base,out=map(lambda p:Path(p).resolve(),(source,base,out))
    if not base.is_file() or base.suffix.lower()!=".glb":raise ValueError("Install numeric common GLB first")
    # Each batch gets an isolated output directory; do not overwrite prior evidence.
    out.mkdir(parents=True,exist_ok=False)
    orig_hash=digest(base);source_hash=digest(source)
    result={"state":"running","approved":False,"target":TARGET,"target_met":False,
            "score":None,"round_limit":rounds,"candidate_limit_per_round":per_round,
            "base_sha256":orig_hash,"source_sha256":source_hash,"rounds":[],
            "hairline":{"state":"not_measured","available_controls":[]},
            "scope":"frontal 2D projection only; hidden depth/texture/hair not approved"}
    try:
        info=intake(source,out/"input");ref=Path(info["reference_image"])
        sys.path.insert(0,str(NUMERIC))
        from audit_anatomy_glb_v4 import glb
        doc,_=glb(base);defs=doc.get("extras",{}).get("v4_numeric_schema",{}).get("controls",{})
        if not defs:raise ValueError("Missing embedded numeric morph schema")
        face_keys={k for keys in AXES.values() for k in keys}
        allowed={k:d for k,d in defs.items() if k in face_keys and d.get("type")=="morph"}
        for group,keys in AXES.items():
            if not all(k in allowed for k in keys):raise ValueError(f"Missing supported {group} controls")
        result["hairline"]["available_controls"]=[k for k in HAIRLINE if k in defs]
        result["hairline"]["reason"]="Bald scoring cannot validate the hairline. Separate observed-hairline detector/calibration required."
        del doc,_
        try:ref_pts=read_front(ref)
        except LandmarkFailure as e:
            ref_pts=None;result["detector_error"]=str(e)
            if not diagnostic or "mediapipe is required" not in str(e).lower():
                result["state"]="blocked_reference_detection";return result
        def evaluate(values,folder,score=True):
            folder.mkdir()
            write(folder/"params.internal.json",{"values":values})
            # Apply to real existing GLB morph parameters. Safety guards report actual values,
            # not requested values, and adjust combined shape or reject unsafe mouth/teeth.
            call([sys.executable,NUMERIC/"apply_numeric.py",base,folder/"params.internal.json",
                  folder/"candidate.glb",folder/"numeric.json"],folder/"apply.log")
            call(["blender","-b","-t",str(max(1,4//jobs)),"--python-exit-code","1","-P",
                  ROOT/"render_front_glb.py","--",folder/"candidate.glb",folder/"bald.png",
                  "--hide-hair","--samples","16","--threads",str(max(1,4//jobs))],folder/"render.log")
            report=json.loads((folder/"numeric.json").read_text())
            metrics=compare_front(ref_pts,read_front(folder/"bald.png")) if score else None
            if metrics:write(folder/"metrics.json",metrics)
            return {"values":values,"actual":{k:report["applied_values"][k] for k in values},
                    "metric":metrics,"folder":folder}
        def keep(candidate):
            folder=candidate["folder"]
            for name,dest in (("candidate.glb","best.glb"),("bald.png","best_bald.png"),("numeric.json","best_numeric.json"),("params.internal.json","best_params.internal.json"),("metrics.json","best_metrics.json")):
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
                initial=safe(task({}))
                if "error" in initial:
                    result["state"]="blocked_baseline_detection";result["baseline_error"]=initial["error"];return result
                best_metric=keep(initial);shutil.copy2(out/"best_bald.png",out/"baseline_bald.png")
                shutil.rmtree(initial["folder"])
                result["baseline_score"]=best_metric["score"]
                with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
                    for r in range(rounds):
                        record={"round":r+1,"trials":[]};result["rounds"].append(record)
                        used=1 if r==0 else 0
                        if r==0:record["trials"].append({"kind":"baseline","score":best_metric["score"]})
                        step=.30*(.60**r);offset=r*8
                        while used<per_round and not best_metric["target_met"]:
                            if r==0 and used==1 and seed and fingerprint(seed) not in seen:
                                seen.add(fingerprint(seed));batch=[("image_seed",seed)]
                            else:
                                batch=choose_batch(best_values,allowed,best_metric,step,seen,offset,min(jobs,per_round-used));offset+=1
                            if not batch:break
                            candidates=list(pool.map(safe,[task(p) for _,p in batch]));used+=len(candidates)
                            for (axis,_),c in zip(batch,candidates):
                                entry={"axis":axis,"requested":c["values"]}
                                if "error" in c:entry["error"]=c["error"]
                                else:
                                    entry.update(score=c["metric"]["score"],actual=c["actual"])
                                    if rank(c["metric"])>rank(best_metric):
                                        best_metric=keep(c);best_values=c["values"];entry["improved"]=True
                                record["trials"].append(entry);shutil.rmtree(c["folder"],ignore_errors=True)
                            write(out/"progress.json",result)
                        record["best_score"]=best_metric["score"]
                        if best_metric["target_met"]:break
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
            final=compare_front(ref_pts,read_front(out/"front_no_hair.png"))
            write(out/"final_metrics.json",final)
            result.update(score=final["score"],target_met=final["target_met"],
                          state="target_met_review_only" if final["target_met"] else "bounded_target_not_met")
            overlay(ref,out/"front_no_hair.png",ref_pts,final,out/"aligned_overlay.png")
        canvas=Image.new("RGB",(1200,640),"#20262d");draw=ImageDraw.Draw(canvas)
        for i,(path,label) in enumerate(((ref,"REFERENCE"),(out/"front_no_hair.png","ACTUAL GLB / BALD"))):
            im=ImageOps.contain(Image.open(path).convert("RGB"),(590,600))
            canvas.paste(im,(i*600+(600-im.width)//2,32+(600-im.height)//2));draw.text((i*600+10,8),label,fill="white")
        canvas.save(out/"reference_vs_bald.png")
        result["candidate_sha256"]=digest(out/"best.glb")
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
