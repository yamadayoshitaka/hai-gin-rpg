"""P561: prepare current character originals for the proven P516/P527/P528 pipeline.
No Lucia dimensions, donor geometry or personal-photo publication.
Run P499 and P506 on the accepted source cells; do not advance through
unresolved pose, landmark, ear, attachment or expression registration.
"""
import argparse, json, os, sys, tempfile, subprocess, hashlib, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
import mediapipe as mp
from p545_current_reference_quality import prepare, load, dump, sha, ROOT, TOOLS, CHARACTERS
from p547_common_measurement import detect
from p557_reregister import VIEWS

def clean_bald(path):
    a=np.asarray(Image.open(path).convert("RGBA")).copy()
    m=a[:,:,3]>=128
    r=max(2,round(max(m.shape)*.0015))
    # Separate thin sheet lines, restore observed pixels near dominant component.
    seed=ndi.binary_opening(m,structure=np.ones((2*r+1,2*r+1),bool))
    lab,n=ndi.label(seed);ct=np.bincount(lab.ravel());ct[0]=0
    if not n or ct.max()<.35*m.sum():return None
    core=lab==ct.argmax()
    fg=m&(ndi.distance_transform_edt(~core)<=r*2.5)
    lab,n=ndi.label(fg);ct=np.bincount(lab.ravel());ct[0]=0
    if not n:return None
    fg=ndi.binary_fill_holes(lab==ct.argmax())
    yy,xx=np.where(fg)
    if len(xx)<10000:return None
    a[:,:,3]=np.uint8(fg)*255
    return a,[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())],int((m&~fg).sum())

def landmark(det,a):
    rgb=a[:,:,:3].copy();rgb[a[:,:,3]<128]=48
    f=detect(det,rgb)
    if not f.get("repeatability_pass"):return None
    return np.asarray(f["points_normalized"],float)*[a.shape[1],a.shape[0]]

def direction(a,b,p,name):
    x0,y0,x1,y1=b;h=y1-y0;m=a[:,:,3]>=128
    def band(t0,t1):
        q=m[int(y0+t0*h):int(y0+t1*h)+1]
        q=q[q.any(1)]
        if not len(q):return float("nan")
        return float(np.median((np.argmax(q,1)+m.shape[1]-1-np.argmax(q[:,::-1],1))*.5))
    skull=band(.12,.30);lower=band(.52,.74)
    contour=(lower-skull)/h
    if p is None: nose=None
    else:nose=float((p[1,0]-skull)/h)
    nominal=VIEWS["bald"][name]
    cues=[]
    if np.isfinite(contour) and abs(contour)>=.035:cues.append(contour)
    if nose is not None and abs(nose)>=.07:cues.append(nose)
    # A detector sign or shape alone is a candidate; never certify from
    # the filename. Two agreeing cues or later visual review are necessary.
    if not cues or min(cues)*max(cues)<0:return None,"unresolved_or_conflicting"
    yaw=math.copysign(abs(nominal),-float(np.median(cues)))
    return int(yaw),"two_cues" if len(cues)==2 else "single_cue_review"

def ear_match(detail,profile):
    # Attempt source-to-source correspondence using observed image features.
    # Distinct AI-generated views may not share enough features. Fail closed.
    sift=cv2.SIFT_create(nfeatures=1500)
    def desc(a):
        g=cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2GRAY)
        fac=min(1.,1024/max(g.shape))
        g=cv2.resize(g,None,fx=fac,fy=fac,interpolation=cv2.INTER_AREA) if fac<1 else g
        return sift.detectAndCompute(g,None)
    k1,d1=desc(detail);k2,d2=desc(profile)
    if d1 is None or d2 is None or min(len(k1),len(k2))<12:return {"inliers":0,"correspondence_pass":False}
    pairs=cv2.BFMatcher(cv2.NORM_L2).knnMatch(d1,d2,k=2)
    good=[p[0] for p in pairs if len(p)==2 and p[0].distance<.70*p[1].distance]
    if len(good)<8:return {"inliers":0,"correspondence_pass":False}
    p=np.float32([k1[g.queryIdx].pt for g in good]);q=np.float32([k2[g.trainIdx].pt for g in good])
    mat,ok=cv2.estimateAffinePartial2D(p,q,method=cv2.RANSAC,ransacReprojThreshold=3.0,maxIters=3000,confidence=.995)
    count=int(ok.sum()) if ok is not None else 0
    # A matching patch is not an ear outline. No invented geometry profile.
    return {"inliers":count,"match_ratio":count/max(1,len(good)),"correspondence_pass":bool(mat is not None and count>=12 and count/len(good)>=.7),"outline_verified":False}

def main():
    a=argparse.ArgumentParser();a.add_argument("--character",choices=CHARACTERS,required=True);a.add_argument("--model",type=Path,required=True);a.add_argument("--out",type=Path,required=True);q=a.parse_args()
    c=q.character;model=q.model.resolve();out=q.out.resolve();out.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(2)
    contract=load(TOOLS/"templates/three-sheet-v1/manifest.json")
    expected={stage+"/"+r["id"] for stage,v in contract["sheets"].items() for r in v["slots"]}
    optional={stage+"/"+r["id"] for stage,v in contract["sheets"].items() for r in v["slots"] if r["allow_absent"]}
    original_repo=Path.cwd()
    with tempfile.TemporaryDirectory(prefix="p561-private-") as td:
        temp=Path(td);src=temp/"input";src.mkdir()
        m,coverage=prepare(c,src)
        slots=m["slots"];missing=expected-set(slots)
        assert not missing-optional,sorted(missing-optional)
        for key,r in slots.items():assert sha((src/r["path"]).read_bytes())==r["sha256"],key
        summary={"revision":"P561","character":c,"source_scope":"current_adopted_candidate_sheets_only","slots":len(slots),"by_stage":coverage["by_stage"],"missing_required_count":len(missing-optional),"optional_absence_count":len(missing&optional),"identity_reference_available":(ROOT/c/"source.webp").is_file(),"geometry_started":False,"private_images_persisted":False,"releaseApproved":False,"status":"SOURCE_HASHES_VERIFIED"}
        dump(out/"summary.json",summary)
        sr=temp/"sr"
        # Do not stream image-derived or private coordinates to public logs.
        result=subprocess.run([sys.executable,str(TOOLS/"p499_alpha_superres.py"),"--character",c,"--model",str(model),"--input-dir",str(src),"--out",str(sr),"--long-edge","4096"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if result.returncode:
            summary.update(status="SUPERRES_FAILED",superres_exit_code=result.returncode);dump(out/"summary.json",summary);raise RuntimeError("P499 failed; private detailed logs not published")
        quality=load(sr/"audit.json")
        good=quality["slots"];blocked=quality["blocked_slots"]
        assert set(good)|set(blocked)==set(slots)
        summary.update(processed_4k=len(good),numeric_pass=sum(r["numeric_review_pass"] for r in good.values()),numeric_fail=sum(not r["numeric_review_pass"] for r in good.values()),blocked_count=len(blocked))
        names=list(VIEWS["bald"]);bald={};bounds={};face={};pose={};ear={}
        clean_count=0
        with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.35) as det:
            for n in names:
                k="bald/"+n
                if k not in good:continue
                path=sr/k/"working_rgba.png"
                assert max(Image.open(path).size)==4096
                cleaned=clean_bald(path)
                if cleaned is None:continue
                ar,b,removed=cleaned
                # Use the exact cleaned source as derived P506 evidence only.
                Image.fromarray(ar).save(path,compress_level=1)
                bald[n]=ar;bounds[n]=b;clean_count+=1
                if n in ("front","left_profile","right_profile","left_45","right_45"):
                    face[n]=landmark(det,ar)
                    if n!="front":pose[n]=direction(ar,b,face[n],n)
            assy_ok=[];vowel_ok=[]
            for n in ("front","right_45","right","left","left_45","joy","anger","sad","surprise","blink","viseme_A","viseme_I","viseme_U","viseme_E","viseme_O"):
                k="assy/"+n
                if k not in good:continue
                ar=np.asarray(Image.open(sr/k/"working_rgba.png").convert("RGBA"))
                p=landmark(det,ar)
                if p is not None:
                    assy_ok.append(n)
                    if n.startswith("viseme_"):vowel_ok.append(n)
                del ar
        for n in ("left","right"):
            k="bald/ear_"+n
            # Both side images are considered; avoid assuming correspondence
            # if the source orientation is unresolved.
            if k not in good:continue
            ar=np.asarray(Image.open(sr/k/"working_rgba.png").convert("RGBA"))
            options=[ear_match(ar,bald[v]) for v in ("left_profile","right_profile") if v in bald]
            if options:ear[n]=max(options,key=lambda r:r["inliers"])
            del ar
        signs=[v[0] for v in pose.values() if v[0] is not None]
        expected_yaw={-90,90,-45,45}
        all_direction_candidates=set(signs)==expected_yaw and len(signs)==4
        direction_confirmed=all_direction_candidates and all(v[1]=="two_cues" for v in pose.values())
        # P506 uses a working directory relative to cwd. Produce its actual
        # measurements from the same source evidence, not a substitute mesh.
        # This is a diagnostic; slot directions are not silently remapped.
        p506_ok=False
        if clean_count==8 and all("bald/"+n in good for n in names):
            intake=temp/"work/p506/intake/corrected";intake.mkdir(parents=True)
            records={}
            for k,r in slots.items():
                p=intake/(k+".png");p.parent.mkdir(parents=True,exist_ok=True)
                if k in good:
                    with Image.open(sr/k/"working_rgba.png") as im, Image.open(src/r["path"]) as raw:
                        native=raw.convert("RGBA");native.putalpha(im.getchannel("A").resize(native.size,Image.Resampling.LANCZOS));native.save(p,compress_level=1)
                else:
                    with Image.open(src/r["path"]) as im:im.convert("RGBA").save(p)
                records[k]={"path":k+".png","native_size":r["native_size"],"sha256":sha(p.read_bytes()),"original_png_sha256":r["sha256"]}
            dump(intake/"candidate_manifest.json",{"character":c,"slots":records,"source_scope":"registration_review_only"})
            env=os.environ.copy();env["P529_4K_ROOT"]=str(sr)
            # P506's input and AI image aspect ratio agree; never use this
            # diagnostic for geometry until camera/landmark gates pass.
            res=subprocess.run([sys.executable,str((original_repo/TOOLS/"p506_measure.py").resolve())],cwd=temp,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            p506_ok=res.returncode==0 and (temp/"work/p506/measure/measurements.json").is_file()
        blockers=[]
        if not direction_confirmed:blockers.append("horizontal source direction correspondence requires review")
        if face.get("front") is None:blockers.append("front facial landmarks not repeatable")
        if clean_count!=8 or not p506_ok:blockers.append("eight-view P506 measurement not complete")
        if len(ear)!=2 or not all(v.get("outline_verified",False) for v in ear.values()):blockers.append("independent source ear outline and attachment coordinates not yet verified")
        if len(vowel_ok)!=5:blockers.append("some vowel images have no repeatable facial landmarks")
        blockers.extend(["P516 remaining Lucia-specific carrier and jaw control points require source-calibrated parameter adapter","P527 hair-to-head registered attachment coordinates not yet verified","P528 measured vowel contours and character speech timing not yet verified"])
        summary.update(status="MEASUREMENT_REVIEW_ONLY",cleaned_head_views=clean_count,p506_measurement_completed=p506_ok,front_landmark_repeatability=face.get("front") is not None,repeatable_bald_face_views=sum(v is not None for v in face.values()),candidate_distinct_horizontal_directions=all_direction_candidates,confirmed_horizontal_direction_gate=direction_confirmed,ear_correspondence_candidates=sum(x["correspondence_pass"] for x in ear.values()),ear_outline_verified_count=0,repeatable_assy_face_slots=len(assy_ok),repeatable_vowel_slots=len(vowel_ok),geometry_allowed=False,blockers=blockers)
        # Only counts/flags; no facial image, numerical landmark coordinates,
        # identity hash, native package or personal source is published.
        dump(out/"summary.json",summary)
        print("P561_PREFLIGHT",json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
