"""P423 green-screen 36-cell intake and same-source Blender adapters.
The source WebP is lossless relative to the generated RGB PNG.
Native evidence stays separate from 2048px resampled working images."""
import argparse,hashlib,json,os,py_compile,subprocess,sys
from pathlib import Path
D=Path("tools/face-reconstruction")
SOURCE=Path("assets/face-jobs/lucia/lucia_green_6x6.webp")
SHA="b8171c9c124d863c67edc099324eab6894d349de52060e6e946d9f4f60191e16"
X=[(3,209),(212,418),(420,626),(629,835),(837,1044),(1047,1252)]
Y=[(4,211),(214,416),(419,630),(633,818),(821,1013),(1015,1220)]
V=["front","left_facing","right_facing","back","top","underside"]
ROWS=[[p+"_"+v for v in V] for p in ("hair_head","bald","groom")]+[
["expression_"+v for v in ("neutral","joy","anger","sad","surprise","closed")],
["viseme_"+v for v in ("A_candidate","I_candidate","U_candidate","E_candidate","O_candidate","closed")],
["detail_"+v for v in ("eyes","nose","lips","ears","brow_lashes","ribbon")]]
def replace(path,old,new):
    s=path.read_text();assert s.count(old)==1,(path,old[:100],s.count(old));path.write_text(s.replace(old,new,1))
def section(path,start,end,new):
    s=path.read_text();a=s.index(start);b=s.index(end,a);path.write_text(s[:a]+new+s[b:])
def compile_py(path):py_compile.compile(str(path),doraise=True)
def verify():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA,"green source checksum mismatch"
    # Fail closed even when an adapter is invoked directly.
    subprocess.run([sys.executable,str(D/"p424_native_gate.py")],check=True)
def intake():
    import cv2,numpy as np
    from PIL import Image,ImageDraw
    verify()
    im=Image.open(SOURCE).convert("RGB");assert im.size==(1254,1254)
    out=Path("work/p412");native=out/"native";hi=out/"cells_2048";masks=out/"masks"
    for p in (native,hi,masks):p.mkdir(parents=True,exist_ok=True)
    review=Image.new("RGB",(6*230,6*250),(34,34,40));draw=ImageDraw.Draw(review)
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml");assert not detector.empty()
    report={"revision":"P423","source_sha256":SHA,"source_size":list(im.size),"layout":"6x6 actual divider coordinates","cells":{},"review_only":True,"releaseApproved":False,"native_detail_recovered":False,"independent_native_cells_required":True,"native_gate_manifest_sha256":json.loads(Path("work/p424/audit.json").read_text())["manifest_sha256"],"working_long_edge":2048,"missing_independent_observations":["left45","right45","side_open_mouth","oral_internal","fun_expression"],"texture_policy":"2048 resampling is not independent detail; native masks and landmarks retained"}
    for i,row in enumerate(ROWS):
        for j,n in enumerate(row):
            box=(X[j][0],Y[i][0],X[j][1],Y[i][1]);candidate=Path("assets/face-jobs/lucia/green_native")/(n+".png")
            crop=Image.open(candidate).convert("RGB");assert min(crop.size)>=512;crop.save(native/(n+".png"))
            a=np.asarray(crop).astype(np.float32);r,g,b=a.transpose(2,0,1);ex=g-np.maximum(r,b)
            alpha=np.clip((95-ex)/70,0,1);alpha[(g>125)&(ex>95)]=0;alpha[(g<70)|(ex<25)]=1
            rgb=a.copy();rgb[:,:,1]=np.where((alpha<1)&(alpha>0),np.minimum(g,np.maximum(r,b)+15),g)
            rgba=Image.fromarray(np.dstack((rgb.astype(np.uint8),(alpha*255).astype(np.uint8))),"RGBA")
            sz=tuple(round(x*2048/max(crop.size)) for x in crop.size)
            rgba.resize(sz,Image.Resampling.LANCZOS).save(hi/(n+".png"))
            mask=alpha>.5;Image.fromarray(np.uint8(mask)*255).save(masks/(n+".png"))
            gray=cv2.cvtColor(np.asarray(crop),cv2.COLOR_RGB2GRAY);required=(i<2 and j==0) or i in (3,4)
            found=[]
            if required:
                found=[list(map(int,x)) for x in detector.detectMultiScale(gray,1.05,3,minSize=(35,35))]
                if not found:found=[[round(int(q)/2) for q in x] for x in detector.detectMultiScale(cv2.resize(gray,None,fx=2,fy=2),1.05,3,minSize=(70,70))]
            ok=bool(.005<mask.mean()<.99 and (found or not required))
            if n.startswith("groom_"):ok=bool(.12<mask.mean()<.75)
            if n=="groom_front":ok=bool(ok and not mask[int(mask.shape[0]*.66),mask.shape[1]//2])
            report["cells"][n]={"box":box,"native_size":list(crop.size),"working_size":list(sz),"native_foreground_fraction":float(mask.mean()),"native_detail_verified":False,"frontal_detection_required":required,"face_boxes":found,"shape_trial_candidate":ok}
            thumb=rgba.copy();thumb.thumbnail((220,220));review.paste(thumb,(j*230+(230-thumb.width)//2,i*250),thumb);draw.text((j*230+4,i*250+225),n,fill="white")
    checks=list(report["cells"].values());required=[v for v in checks if v["frontal_detection_required"]]
    report["frontal_detection"]={"detected":sum(bool(v["face_boxes"]) for v in required),"expected":len(required)}
    report["shape_trial_candidate"]=all(v["shape_trial_candidate"] for v in checks)
    report["status"]="intake_complete" if report["shape_trial_candidate"] else "intake_needs_review"
    review.save(out/"split_review.jpg",quality=94);(out/"audit.json").write_text(json.dumps(report,indent=2))
    print("P423_INTAKE="+json.dumps({"cells":len(checks),"frontal_detection":report["frontal_detection"],"groom_fractions":{k:v["native_foreground_fraction"] for k,v in report["cells"].items() if k.startswith("groom_")},"rejected":[k for k,v in report["cells"].items() if not v["shape_trial_candidate"]]}),flush=True)
    assert report["shape_trial_candidate"],"source intake quality gate failed"
def anatomy():
    verify()
    subprocess.run([sys.executable,str(D/"p413_anatomy_adapter.py")],check=True)
    subprocess.run([sys.executable,str(D/"p414_quality_patch.py")],check=True)
    p=D/"p372_common_input.py"
    replace(p,'    margins=np.concatenate((x[:max(3,h//2),:3].reshape(-1,3),x[:max(3,h//2),-3:].reshape(-1,3)))','''    # Green screen: exclude chroma background using real native pixels.
    r,g,b=x[:,:,0],x[:,:,1],x[:,:,2];ex=g-np.maximum(r,b)
    green=(g>=70)&(ex>60)
    if green.mean()>.025:
        m=~green
        lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
        assert cnt.max()>m.size*.05,"missing green-screen foreground"
        return lab==cnt.argmax()
    margins=np.concatenate((x[:max(3,h//2),:3].reshape(-1,3),x[:max(3,h//2),-3:].reshape(-1,3)))''')
    p=D/"p392_anatomical_fit.py"
    replace(p,'        A["input_skin_restore"]={"actual_4k_sampling":False,"legacy_workflow":True}', '''        # Preserve native mask coordinates while sampling a 2048px
        # texture working image, with outside-mask color padding.
        corrected=[]
        for v,axis,cam,rgb,mask in rawviews:
            foreground=mask>.5
            _,ix=ndi.distance_transform_edt(~foreground,return_indices=True)
            rgb=np.asarray(rgb,np.float32).copy()
            rgb[~foreground]=rgb[ix[0][~foreground],ix[1][~foreground]]
            h,w=rgb.shape[:2];size=tuple(round(x*2048/max(h,w)) for x in (w,h))
            image=Image.fromarray(np.uint8(np.clip(rgb,0,255))).resize(size,Image.Resampling.LANCZOS)
            corrected.append((v,axis,cam,np.asarray(image),mask))
        rawviews=corrected
        A["input_skin_restore"]={"actual_4k_sampling":False,"working_long_edge":2048,"native_masks_preserved":True,"new_native_detail_recovered":False,"green_background_color_padding":True}''')
    compile_py(D/"p372_common_input.py");compile_py(p)
def face():
    verify()
    p=D/"p415_face_adapter.py"
    replace(p,'Path("assets/face-jobs/lucia/lucia_6x6.webp")','Path("assets/face-jobs/lucia/lucia_green_6x6.webp")')
    subprocess.run([sys.executable,str(p)],check=True)
    p=D/"p398_full_assembly.py"
    # Test all four actually provided expressions, not invented fun pose.
    a='    for emo in ("joy","anger","sadness","fun"):\n        if emo not in morphs or "speech_fix_"+emo not in morphs:'
    replace(p,a,'    for emo in ("joy","anger","sadness","surprise"):\n        if emo not in morphs or "speech_fix_"+emo not in morphs:')
    replace(p,'    A["speech_quality"]=speech_pose_review(skin,scene,render,material,montage,O,morphs);save()', '''    A["speech_quality"]=speech_pose_review(skin,scene,render,material,montage,O,morphs);save()
    A["speech_release_gate"]={"closed_mouth_actual_render_proxy":bool(A["speech_quality"]["passed_proxy"]),"actual_audio_clock_verified":False,"requires_full_dialogue_test":True,"required_mouth_rest":"M","required_bilabial_closure":["m","b","p"],"active_expression_correction":"speech_fix_<expression>"}
    (O/"p423_speech_contract.json").write_text(json.dumps(A["speech_release_gate"],indent=2))
    save()''')
    compile_py(p)
def groom():
    verify()
    p=D/"p417_groom_trial.py"
    replace(p,'"revision":"P422"','"revision":"P423"')
    section(p,"def mask(im):","def blue(im):",'''def mask(im):
    x=im.astype(np.float32);r,g,b=x.transpose(2,0,1);ex=g-np.maximum(r,b)
    background=(g>=70)&(ex>60)
    assert background.mean()>.025,"green background not recognized"
    return ~background
def reviewed_groom_mask(im,n):
    f=mask(im)
    assert .12<float(f.mean())<.75,"invalid native groom mask"
    if n=="front":assert not f[int(f.shape[0]*.66),f.shape[1]//2],"front opening obstructed"
    A.setdefault("reviewed_native_groom",{})[n]={"pixels":int(f.sum()),"fraction":float(f.mean()),"method":"native green key; no old trace coordinates","not_ground_truth":True}
    return f
''')
    replace(p,'tile=512;atlas=Image.new("RGB",(tile*2,tile*2))','tile=1024;atlas=Image.new("RGB",(tile*2,tile*2))')
    replace(p,'P422 provisional hair quality gate failed','P423 provisional hair quality gate failed')
    compile_py(p)
if __name__=="__main__":
    {"intake":intake,"anatomy":anatomy,"face":face,"groom":groom}[sys.argv[1]]()
