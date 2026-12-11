"""Common, image-driven measurement entry. Character ID selects input only.
No manual character profile, existing mesh, legacy fallback or invented landmark.
Geometry consumers are not yet migrated: the output is measured review evidence.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np, cv2, mediapipe as mp
from PIL import Image, ImageDraw, ImageOps
from p545_current_reference_quality import prepare, load, dump, sha
ROOT=Path("assets/face-jobs")
TOOLS=Path(__file__).resolve().parent
# These are MediaPipe model topology indices, not a specific person's coordinates.
FEATURES={
 "face_outline":[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109],
 "eye_image_left":[33,160,158,133,153,144],
 "eye_image_right":[362,385,387,263,373,380],
 "iris_image_left":[468,469,470,471,472],
 "iris_image_right":[473,474,475,476,477],
 "nose_outline":[168,6,197,195,5,4,1,19,94,2,97,98,64,49,48,115,220,45],
 "nose_tip":[1],
 "lip_outer":[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146],
 "lip_inner":[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95],
 "brow_image_left":[70,63,105,66,107],
 "brow_image_right":[336,296,334,293,300],
 "chin":[152]
}
FACE_KEYS={"bald/front","bald/left_45","bald/right_45","bald/left_profile","bald/right_profile","assy/front","assy/right_45","assy/right","assy/left","assy/left_45","assy/joy","assy/anger","assy/sad","assy/surprise","assy/blink","assy/viseme_A","assy/viseme_I","assy/viseme_U","assy/viseme_E","assy/viseme_O"}
def detect(detector,rgb):
    h,w=rgb.shape[:2]
    hits=[]
    for edge,pad in ((640,32),(896,48),(1024,48)):
        scale=(edge-2*pad)/max(w,h)
        rw,rh=max(1,round(w*scale)),max(1,round(h*scale))
        x,y=(edge-rw)//2,(edge-rh)//2
        a=np.full((edge,edge,3),48,np.uint8)
        a[y:y+rh,x:x+rw]=cv2.resize(rgb,(rw,rh),interpolation=cv2.INTER_AREA)
        r=detector.process(a)
        if not r.multi_face_landmarks:continue
        p=np.array([[(lm.x*edge-x)/rw,(lm.y*edge-y)/rh] for lm in r.multi_face_landmarks[0].landmark])
        if p.shape!=(478,2) or not np.isfinite(p).all():continue
        if np.ptp(p[:468,0])<.08 or np.ptp(p[:468,1])<.08:continue
        if (p[:468]<-.03).any() or (p[:468]>1.03).any():continue
        hits.append(p)
    if not hits:return {"detected":False,"reason":"no usable face landmark detection"}
    p=np.median(np.stack(hits),axis=0)
    spread=float(np.median(np.linalg.norm(np.stack(hits)-p[None],axis=2)))
    return {"detected":True,"trials":len(hits),"median_repeatability_normalized":spread,"repeatability_pass":len(hits)>=2 and spread<=.012,"points_normalized":p.tolist(),"features_normalized":{k:p[v].tolist() for k,v in FEATURES.items()},"semantic_approved":False,"depth_measured":False}
def silhouettes(mask):
    h,w=mask.shape
    yy,xx=np.where(mask)
    if not len(xx):return {"valid":False,"reason":"empty foreground"}
    x0,y0,x1,y1=map(int,(xx.min(),yy.min(),xx.max(),yy.max()))
    # Sample real 4K mask rows, not a stored person's dimensions.
    rows=[]
    for y in np.rint(np.linspace(y0,y1,2561)).astype(int):
        x=np.flatnonzero(mask[y])
        rows.append([int(y),int(x[0]),int(x[-1])] if len(x) else [int(y),None,None])
    contours,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    return {"valid":True,"bbox":[x0,y0,x1,y1],"working_size":[w,h],"foreground_fraction":float(mask.mean()),"touches_image_border":bool(x0==0 or y0==0 or x1==w-1 or y1==h-1),"rows":rows,"contour_count":len(contours),"contour_points":sum(len(p) for p in contours)}
def review(p,rgb,mask,face,outline,key,quality):
    im=Image.fromarray(rgb);im.thumbnail((400,400))
    d=ImageDraw.Draw(im);w,h=im.size
    if face.get("detected"):
        for tag,pts in face["features_normalized"].items():
            q=[(float(x)*w,float(y)*h) for x,y in pts]
            if len(q)>2:d.line(q+[q[0]],fill=(30,235,130),width=1)
            else:
                for x,y in q:d.ellipse((x-2,y-2,x+2,y+2),fill=(255,180,30))
    base=Image.new("RGB",(860,460),(28,32,38));draw=ImageDraw.Draw(base)
    base.paste(im,((420-w)//2,28))
    mm=Image.fromarray(mask.astype(np.uint8)*255).convert("RGB");mm.thumbnail((400,400));base.paste(mm,(430+(420-mm.width)//2,28))
    draw.text((6,6),key+" / 4K pixels and detected features",fill="white")
    draw.text((6,434),"native="+str(quality["native_size"])+" numeric="+str(quality["numeric_review_pass"])+" landmarks="+str(face.get("detected",False))+" / not approved",fill="white")
    p.parent.mkdir(parents=True,exist_ok=True);base.save(p,quality=92)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--character",required=True);parser.add_argument("--model",type=Path,required=True);parser.add_argument("--out",type=Path,required=True);a=parser.parse_args()
    c=a.character;out=a.out;out.mkdir(parents=True,exist_ok=True)
    # The current selected input contract is identical for every character.
    src=out/"input";src.mkdir(exist_ok=True)
    dump(out/"summary.json",{"character":c,"status":"INTAKE_STARTED","geometry_started":False,"releaseApproved":False})
    m,coverage=prepare(c,src)
    current=load(ROOT/"current-reference-p545"/c/"source_manifest.json")
    # prepare() returns Python tuples for crop boxes; persisted JSON uses lists.
    # Compare the complete canonical JSON data, without dropping hashes or fields.
    m=json.loads(json.dumps(m,ensure_ascii=False))
    assert m==load(src/"candidate_manifest.json"),"prepared manifest serialization mismatch"
    expected=current["slots"];actual=m["slots"]
    differences={}
    for key in sorted(set(expected)|set(actual)):
        if key not in expected or key not in actual:
            differences[key]={"reason":"missing_or_extra_slot"}
        elif actual[key]!=expected[key]:
            differences[key]={k:{"expected":expected[key].get(k),"actual":actual[key].get(k)} for k in sorted(set(expected[key])|set(actual[key])) if expected[key].get(k)!=actual[key].get(k)}
    dump(out/"source_verification.json",{"character":c,"expected_count":len(expected),"actual_count":len(actual),"differences":differences,"verified":not differences})
    if differences:
        dump(out/"summary.json",{"character":c,"status":"SOURCE_VERIFICATION_FAILED","difference_count":len(differences),"geometry_started":False,"releaseApproved":False})
        raise ValueError("current source selection differs: "+json.dumps(differences,ensure_ascii=False))
    for key,q in actual.items():
        assert sha((src/q["path"]).read_bytes())==q["sha256"],key
    print("P548_SOURCE_VERIFIED",c,len(actual),flush=True)
    source=ROOT/c/"source.webp";assert source.is_file(),"same-character original missing"
    identity=sha(source.read_bytes())
    status={"character":c,"source_scope":"today_two_transfer_archives_only","identity_reference_sha256":identity,"mapped_cells":len(m["slots"]),"missing_required":coverage["missing_nonoptional"],"optional_absence_pending":coverage["optional_missing_pending_confirmation"],"old_mesh_used":False,"manual_character_measurement_used":False,"geometry_started":False,"releaseApproved":False}
    status.update(status="SOURCE_VERIFIED",source_manifest_verified=True)
    dump(out/"summary.json",status)
    assert m["slots"]
    sr=out/"sr"
    subprocess.run([sys.executable,str(TOOLS/"p499_alpha_superres.py"),"--character",c,"--model",str(a.model),"--input-dir",str(src),"--out",str(sr),"--long-edge","4096"],check=True)
    audit=load(sr/"audit.json");assert set(audit["slots"])|set(audit["blocked_slots"])==set(m["slots"])
    cv2.setNumThreads(2)
    measurements={}
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.35) as detector:
        for key,q in audit["slots"].items():
            f=sr/key/"working_rgba.png"
            with Image.open(f) as im:
                a0=np.asarray(im.convert("RGBA"))
            assert max(a0.shape[:2])==4096
            mask=a0[:,:,3]>=128
            rgb=np.asarray(a0[:,:,:3]).copy()
            rgb[~mask]=48
            outline=silhouettes(mask)
            face=detect(detector,rgb) if key in FACE_KEYS else {"detected":False,"reason":"not a full-face measurement slot"}
            measurements[key]={"input_png_sha256":m["slots"][key]["sha256"],"working_png_sha256":sha(f.read_bytes()),"numeric_review_pass":q["numeric_review_pass"],"silhouette":outline,"face":face,"semantic_approved":False}
            if key in FACE_KEYS or key in {"hair/front","hair/back","hair/top","hair/bottom","bald/top","bald/bottom"}:
                review(out/"review"/(key+".jpg"),rgb,mask,face,outline,key,q)
            print("P548_MEASURED",c,key,face.get("detected",False),flush=True)
            del a0,mask,rgb
    dump(out/"measurements.json",{"character":c,"identity_reference_sha256":identity,"slots":measurements,"coordinate_system":"normalized image, row extrema in working 4K pixels","ear_attachment_trace_verified":False,"hair_assy_registration_verified":False,"vowel_trace_verified":False})
    front=measurements.get("bald/front",{}).get("face",{})
    status.update(processed_4k=len(measurements),numeric_pass=sum(q["numeric_review_pass"] for q in audit["slots"].values()),numeric_fail=[k for k,q in audit["slots"].items() if not q["numeric_review_pass"]],blocked=list(audit["blocked_slots"]),detected_face_slots=[k for k,v in measurements.items() if v["face"].get("detected")],repeatable_face_slots=[k for k,v in measurements.items() if v["face"].get("repeatability_pass")],front_landmarks_detected=front.get("detected",False),remaining_geometry_adapters=["P516 ear/profile and local anatomical correction","P527 source hair/assembly registration","P528 source vowel contours and same-character speech"],status="MEASUREMENT_REVIEW_ONLY")
    dump(out/"summary.json",status)
    print("COMMON_MEASUREMENT_RESULT",json.dumps(status,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
