"""P562 source adapter for the existing P516/P527/P528 Blender algorithms.
Only the selected character's three source sheets are read. Coordinates,
ear matches and unseen depth are diagnostic estimates, not approved anatomy.
All image-derived artifacts stay in the runner until encrypted export.
"""
import argparse, math, os, sys, subprocess, json, hashlib
from pathlib import Path
import numpy as np, cv2, mediapipe as mp
from PIL import Image
from scipy import ndimage as ndi
from p545_current_reference_quality import prepare,load,dump,sha,ROOT,TOOLS
from p561_registered_source_preflight import clean_bald,landmark,direction
from p557_reregister import VIEWS

def put(p,a):
    p.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(a).save(p,compress_level=2)

def box(mask):
    y,x=np.where(mask)
    assert len(x)>100,"empty foreground"
    return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]

def center_band(a,b):
    x0,y0,x1,y1=b;h=y1-y0;m=a[:,:,3]>=128
    q=m[int(y0+.12*h):int(y0+.30*h)+1]
    q=q[q.any(1)]
    assert len(q)
    return float(np.median((np.argmax(q,1)+m.shape[1]-1-np.argmax(q[:,::-1],1))/2))

def transform(points,cam,side_sign=1):
    x0,y0,x1,y1=cam["bbox"];h=y1-y0;mid=(x0+x1)/2
    u=(points[:,0]-mid)/h+cam["offset"]
    z=(y0-points[:,1])/h
    return np.column_stack(((side_sign*u+.55)/1.1*383,(.05-z)/1.1*383))

def ear_registration(ar,detail,cam,side,front,frontcam):
    """Fit actual close-up gradients to a lateral source, then trace the
    observed edge support in that patch. No mirrored Lucia template."""
    # Ear crops may be opaque close-ups, so do not interpret alpha as ear.
    gray=cv2.cvtColor(ar[:,:,:3],cv2.COLOR_RGB2GRAY)
    factor=768/max(gray.shape)
    g=cv2.resize(gray,None,fx=factor,fy=factor,interpolation=cv2.INTER_AREA)
    mask=cv2.resize(ar[:,:,3],(g.shape[1],g.shape[0]),interpolation=cv2.INTER_NEAREST)>=128
    d=cv2.cvtColor(detail[:,:,:3],cv2.COLOR_RGB2GRAY)
    dh,dw=d.shape
    # Exclude frame/labels at extreme tile edges.
    d=d[int(.09*dh):int(.91*dh),int(.09*dw):int(.91*dw)]
    def gradient(im):
        q=cv2.GaussianBlur(im,(3,3),0)
        return cv2.magnitude(cv2.Sobel(q,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(q,cv2.CV_32F,0,1,ksize=3))
    gg=gradient(g);x0,y0,x1,y1=np.array(cam["bbox"])*factor;hh=y1-y0;ww=x1-x0
    # Restrict to cranial side, at the measured front cheek/ear height.
    fidx=234 if side<0 else 454
    eye_y=float(np.mean(front[[33,133,362,263],1]))
    mouth_y=float(np.mean(front[[61,291],1]))
    fh=frontcam["bbox"][3]-frontcam["bbox"][1]
    fy0=frontcam["bbox"][1]
    ear_y=(front[fidx,1]-fy0)/fh
    span=(mouth_y-eye_y)/fh
    cy=y0+ear_y*hh
    # Search the central/posterior profile, not the nose/front edge.
    ax0=max(0,int(x0+.23*ww));ax1=min(g.shape[1],int(x0+.83*ww))
    ay0=max(0,int(cy-1.1*span*hh));ay1=min(g.shape[0],int(cy+1.05*span*hh))
    roi=gg[ay0:ay1,ax0:ax1]
    trials=[]
    for scale in np.linspace(.65,1.65,9):
        th=max(14,round(span*hh*scale));tw=max(12,round(th*d.shape[1]/d.shape[0]))
        if th>=roi.shape[0] or tw>=roi.shape[1]:continue
        td=cv2.resize(d,(tw,th),interpolation=cv2.INTER_AREA)
        tg=gradient(td)
        q=cv2.matchTemplate(roi,tg,cv2.TM_CCOEFF_NORMED)
        q=np.nan_to_num(q,nan=-1.)
        # Ensure candidate center lies on the observed head.
        yy,xx=np.indices(q.shape)
        ok=mask[ay0+yy+th//2,ax0+xx+tw//2]
        q[~ok]=-1
        _,score,_,loc=cv2.minMaxLoc(q)
        trials.append((float(score),ax0+loc[0],ay0+loc[1],tw,th,td))
    assert trials,"ear detail cannot be aligned to a lateral image"
    score,x,y,w,h,td=max(trials,key=lambda z:z[0])
    # Trace outer evidence from the registered detail's gradient envelope;
    # if its outline is weak, record that uncertainty and keep only the
    # measured support envelope rather than using an old character trace.
    e=gradient(td);v=e[e>0];assert len(v)>20,"ear detail has no edge evidence"
    threshold=np.percentile(v,64)
    edge=(e>=threshold).astype(np.uint8)*255
    edge[:2]=0;edge[-2:]=0;edge[:,:2]=0;edge[:,-2:]=0
    edge=cv2.morphologyEx(edge,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    contours,_=cv2.findContours(edge,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    assert contours,"no ear contour evidence"
    pts=np.concatenate([p.reshape(-1,2) for p in contours if len(p)>=3],axis=0)
    hull=cv2.convexHull(pts.astype(np.float32)).reshape(-1,2)
    assert len(hull)>=5 and cv2.contourArea(hull.astype(np.float32))>30
    hull=cv2.approxPolyDP(hull.astype(np.float32),.7,True).reshape(-1,2)
    if len(hull)<5:hull=cv2.convexHull(pts.astype(np.float32)).reshape(-1,2)
    raw=(hull+[x,y])/factor
    q=transform(raw,cam,side)
    mid=q.mean(0)
    assert np.ptp(q[:,0])>3 and np.ptp(q[:,1])>7
    return {"outline":q.tolist(),"center":mid.tolist(),"lobe_y":float(np.percentile(q[:,1],68)),"template_correlation":score,"outline_method":"observed gradient hull of source detail registered to profile","semantic_approved":False}

def lip_trace(p,source_sha):
    # Intersect MediaPipe-observed upper/lower outer and inner contours at
    # nine measured horizontal positions. No Lucia vowel template.
    outer=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]
    inner=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]
    def ys(poly,x):
        hits=[]
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            if abs(a[0]-b[0])>1e-6 and min(a[0],b[0])<=x<=max(a[0],b[0]):
                hits.append(float(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])))
        return (min(hits),max(hits)) if hits else None
    o=p[outer];i=p[inner];x=np.linspace(o[:,0].min()+.15,o[:,0].max()-.15,9)
    rows=[]
    for u in x:
        oo=ys(o,u);assert oo is not None
        ii=ys(i,u)
        if ii is None:ii=(float(np.mean(oo)),)*2
        rows.append([oo[0],np.clip(ii[0],oo[0],oo[1]),np.clip(ii[1],oo[0],oo[1]),oo[1]])
    return {"x":x.tolist(),"rows":np.asarray(rows).T.tolist(),"nose_y":float(p[2,1]),"chin_y":float(p[152,1]),"source_sha256":source_sha,"trace_kind":"source detector contour intersections, unapproved"}

def main():
    a=argparse.ArgumentParser();a.add_argument("--character",required=True);a.add_argument("--model",type=Path,required=True);a.add_argument("--out",type=Path,required=True);q=a.parse_args()
    c=q.character;out=q.out;out.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(2)
    contract=load(TOOLS/"templates/three-sheet-v1/manifest.json")
    expected={stage+"/"+v["id"] for stage,s in contract["sheets"].items() for v in s["slots"]}
    optional={stage+"/"+v["id"] for stage,s in contract["sheets"].items() for v in s["slots"] if v["allow_absent"]}
    src=out/"source";src.mkdir(exist_ok=True);m,cov=prepare(c,src);slots=m["slots"]
    # When an explicit restored source is supplied, verify it against the
    # archive selection and use those exact files as the working inputs.
    restored=os.environ.get("P594_REGISTERED_SOURCE")
    if restored:
        import shutil
        source=Path(restored).resolve()
        assert load(source/"candidate_manifest.json")==load(src/"candidate_manifest.json"),"registered source manifest mismatch"
        for key,r in slots.items():
            p=(source/r["path"]).resolve()
            assert p.is_relative_to(source) and sha(p.read_bytes())==r["sha256"],key
            shutil.copyfile(p,src/r["path"])
        print("P594_REGISTERED_SOURCE_VERIFIED",c,len(slots),flush=True)
    missing=expected-set(slots);assert not missing-optional,"missing required source"
    assert all(sha((src/r["path"]).read_bytes())==r["sha256"] for r in slots.values())
    # The character's adopted-sheet bundle is the identity provenance here,
    # not a nonexistent source.webp or a borrowed identity photograph.
    identity=sha(json.dumps(sorted({r["member_sha256"] for r in slots.values()})).encode())
    sr=out/"sr"
    p=subprocess.run([sys.executable,str(TOOLS/"p499_alpha_superres.py"),"--character",c,"--model",str(q.model),"--input-dir",str(src),"--out",str(sr),"--long-edge","4096"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (out/"superres.log").write_text(p.stdout);assert p.returncode==0,"P499 error"
    qa=load(sr/"audit.json")
    assert set(qa["slots"])==set(slots) and all(v["numeric_review_pass"] for v in qa["slots"].values()),"4K numeric gate failed"
    bald={};bboxes={};faces={};poses={};stage_faces={}
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.35) as det:
        for n in VIEWS["bald"]:
            result=clean_bald(sr/("bald/"+n)/"working_rgba.png")
            assert result is not None,"bald cleanup failed"
            ar,b,_=result;bald[n]=ar;bboxes[n]=b
            if n in ("front","left_profile","right_profile","left_45","right_45"):
                faces[n]=landmark(det,ar)
                if n!="front":poses[n]=direction(ar,b,faces[n],n)
        assert faces["front"] is not None,"front landmark detection failed"
        for n in ("front","right_45","right","left","left_45","joy","anger","sad","surprise","blink","viseme_A","viseme_I","viseme_U","viseme_E","viseme_O"):
            k="assy/"+n
            ar=np.asarray(Image.open(sr/k/"working_rgba.png").convert("RGBA"))
            pts=landmark(det,ar)
            if pts is None and n in ("front","joy","anger","sad","surprise","blink","viseme_A","viseme_I","viseme_U","viseme_E","viseme_O"):
                # Retry native source with original background, no invented points.
                rgb=np.asarray(Image.open(src/slots[k]["path"]).convert("RGB"))
                pts=landmark(det,np.dstack((rgb,np.full(rgb.shape[:2],255,np.uint8))))
                if pts is not None:
                    pts=pts*np.array([ar.shape[1]/rgb.shape[1],ar.shape[0]/rgb.shape[0]])
            if pts is not None:stage_faces[n]=pts
            del ar
    # All four directions were found in P561; explicitly remap the actual
    # detected signs to the original P516 coordinate convention.
    yaw_to_name={VIEWS["bald"][n]:n for n in poses}
    mapping={n:n for n in VIEWS["bald"] if n not in poses}
    for n,(yaw,why) in poses.items():
        assert yaw in yaw_to_name,"unresolved horizontal direction"
        name=yaw_to_name[yaw];assert name not in mapping,"duplicate horizontal direction"
        mapping[name]=n
    assert set(mapping)==set(VIEWS["bald"])
    # Preserve real observed pixel crops and keep a separate camera model.
    # Eye midpoint on front fixes x; crown-center priors on profiles fix y.
    # Align vertical scale/translation where repeated landmarks exist.
    f=faces["front"];fb=bboxes["front"];fh=fb[3]-fb[1]
    fmid=float(np.mean(f[[33,133,362,263],0]))
    ids=[168,6,197,195,5,4,1,2,0,13,14,17,152]
    zfront=(f[ids,1]-fb[1])/fh
    cams={};registered=out/"registered_4k"
    for n,source in mapping.items():
        ar=bald[source];b=list(bboxes[source]);h=b[3]-b[1]
        y0,y1=b[1],b[3];p=faces.get(source)
        fit="crown-neck estimated"
        if n not in ("front","back","top","bottom") and p is not None:
            hfit,yfit=np.linalg.lstsq(np.column_stack((zfront,np.ones(len(ids)))),p[ids,1],rcond=None)[0]
            if .78<hfit/h<1.24 and abs(yfit-y0)<.12*h:
                y0=int(round(yfit));y1=int(round(yfit+hfit));fit="common front facial landmark vertical fit"
        bb=[b[0],y0,b[2],y1];h=y1-y0
        anchor=fmid if n=="front" else center_band(ar,b)
        off=((b[0]+b[2])*.5-anchor)/h
        cams[n]={"bbox":bb,"observed_bbox":b,"offset":float(off),"source_slot":source,"method":fit}
        put(registered/("bald/"+n)/"working_rgba.png",ar)
    # Generate a temporary native manifest for the existing consumers.
    # Optional absent cells remain absent, never filled with synthetic photos.
    corrected=Path("work/p506/intake/corrected");native=Path("work/p528/face_input/native")
    native_slots={};corrected_slots={}
    for key in slots:
        stage,n=key.split("/");source=stage+"/"+mapping[n] if stage=="bald" and n in mapping else key
        orig=slots[source];rgb=np.asarray(Image.open(src/orig["path"]).convert("RGB"))
        rgba=np.dstack((rgb,np.full(rgb.shape[:2],255,np.uint8)))
        raw=sr/source/"working_rgba.png"
        ai=registered/key/"working_rgba.png"
        if not ai.exists():
            ai.parent.mkdir(parents=True,exist_ok=True)
            import shutil
            shutil.copyfile(raw,ai)
        with Image.open(ai) as im:alpha=np.asarray(im.getchannel("A").resize((rgb.shape[1],rgb.shape[0]),Image.Resampling.LANCZOS))
        rgba[:,:,3]=alpha
        npth=native/(key+".png");cpth=corrected/(key+".png")
        put(npth,rgba);put(cpth,rgba)
        rec={"path":key+".png","native_size":[rgb.shape[1],rgb.shape[0]],"sha256":sha(npth.read_bytes()),"source_sha256":orig["sha256"],"original_png_sha256":sha(npth.read_bytes()),"source_slot":source}
        native_slots[key]=rec;corrected_slots[key]={**rec,"sha256":sha(cpth.read_bytes())}
    for folder,recs in ((native,native_slots),(corrected,corrected_slots)):
        dump(folder/"candidate_manifest.json",{"character":c,"identity_sha256":identity,"identity_basis":"adopted sheet bundle hashes","slots":recs})
    env=os.environ.copy();env["P529_4K_ROOT"]=str(registered.resolve())
    res=subprocess.run([sys.executable,str(TOOLS/"p506_measure.py")],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (out/"p506.log").write_text(res.stdout);assert res.returncode==0,"P506 failed"
    dm=Path("work/p506/measure/measurements.json");data=load(dm);dump(out/"observed_measurements.json",data)
    for n,v in cams.items():
        if n in ("top","bottom"):continue
        data[n]["bbox"]=v["bbox"]
    dump(dm,data)
    # P516's 383px canonical coordinates derived from actual camera transforms.
    def fr(ids):return transform(f[ids],cams["front"]).tolist()
    eyes=[np.mean(transform(f[ix],cams["front"]),axis=0).tolist() for ix in ([33,133,160,158,153,144],[362,263,385,387,373,380])]
    eyes.sort(key=lambda x:x[0])
    profile={"character":c,"identity_sha256":identity,"front_png_sha256":native_slots["bald/front"]["sha256"],"view_offsets":{n:cams[n]["offset"] for n in ("front","back","left_profile","right_profile","left_45","right_45")},"crown_chin_ratio":float((f[152,1]-fb[1])/fh),"eye_centers":eyes,"eye_outlines":{"-1":fr([33,160,158,133,153,144]),"1":fr([362,385,387,263,373,380])},"nose_center":fr([1])[0],"mouth_center":np.mean(transform(f[[61,291]],cams["front"]),axis=0).tolist(),"nose_outline":fr([168,6,197,195,5,4,1,19,94,2,97,98,64,49,48,115,220,45]),"lip_outline":fr([61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]),"ears":{},"vowel_traces":{},"source_estimated":True}
    assert .5<profile["crown_chin_ratio"]<1.1,"unreasonable crown-chin ratio"
    for label,n,detail,side in [("L","right_profile","ear_left",-1),("R","left_profile","ear_right",1)]:
        ar=bald[mapping[n]]
        dr=np.asarray(Image.open(sr/("bald/"+detail)/"working_rgba.png").convert("RGBA"))
        profile["ears"][label]=ear_registration(ar,dr,cams[n],side,f,cams["front"])
        del dr
    # Source-specific expressions and mouth contours for P528.
    asset=ROOT/c/"three-sheet-v1";asset.mkdir(parents=True,exist_ok=True)
    frames={};required=["neutral","joy","anger","sad","surprise","blink",*list("AIUEO")]
    for name in required:
        n="front" if name=="neutral" else "viseme_"+name if name in "AIUEO" else name
        assert n in stage_faces,"expression source detector could not register required slot"
        k="assy/"+n;r=native_slots[k];p=stage_faces[n].copy()
        with Image.open(sr/k/"working_rgba.png") as im:w,h=im.size
        p*=np.array(r["native_size"])/[w,h]
        eye=[p[[33,133,160,158,153,144]].mean(0),p[[362,263,385,387,373,380]].mean(0)]
        eye=sorted(eye,key=lambda v:v[0])
        mouth=p[[61,291,0,17,13,14]]
        assert mouth[1,0]>mouth[0,0]
        # Preserve actual observed landmarks; resolve detector subpixel row
        # inversion at closed mouth only by coincident boundary midpoint.
        for i,j in ((2,3),(4,5)):
            if mouth[i,1]>mouth[j,1]:mouth[i,1]=mouth[j,1]=(mouth[i,1]+mouth[j,1])/2
        frames[name]={"slot":k,"source_sha256":r["sha256"],"eyes":np.asarray(eye).tolist(),"mouth":mouth.tolist(),"brows":p[[70,105,107,336,334,300]].tolist(),"visible_teeth_fraction_estimate":0.,"visible_tongue_fraction_estimate":0.,"native_coordinates":True,"seed_mode":"source detector, visibility unverified"}
        if name in "AIUEO":profile["vowel_traces"][name]=lip_trace(p,r["sha256"])
    dump(asset/"expression_landmarks.json",{"character":c,"annotation":"P562 detected source landmarks, review only","frames":frames})
    dump(out/"geometry_profile.json",profile)
    # Native hair-only input with original RGB provenance and FSRCNN masks.
    hi=Path("work/p527/intake");hi.mkdir(parents=True,exist_ok=True);hslots={}
    hair_colors=[]
    for j,n in enumerate(VIEWS["hair"]):
        k="hair/"+n;r=slots[k];a=np.asarray(Image.open(sr/k/"working_rgba.png").convert("RGBA"))
        m=a[:,:,3]>=128;assert m.sum()>10000
        raw=np.asarray(Image.open(src/r["path"]).convert("RGB"))
        hpth=hi/(k+".png");rpth=hi/("raw/"+k+".png")
        alpha=np.asarray(Image.fromarray(a[:,:,3]).resize((raw.shape[1],raw.shape[0]),Image.Resampling.LANCZOS))
        put(hpth,np.dstack((raw,alpha)));put(rpth,raw)
        hair_colors.append(np.median(a[:,:,:3][ndi.binary_erosion(m,iterations=3)][::32],axis=0))
        hslots[k]={"path":k+".png","sha256":sha(hpth.read_bytes()),"native_size":[raw.shape[1],raw.shape[0]],"sheet_cell":[j//5,j%5],"raw_source_path":str(rpth.resolve()),"working_rgba":str((sr/k/"working_rgba.png").resolve())}
    haircolor=np.median(hair_colors,axis=0)
    dump(hi/"candidate_manifest.json",{"character":c,"identity_sha256":identity,"slots":hslots,"source_report":{"character":c,"strict_input_pass":False,"review_only":True,"source_count":len(hslots)}})
    # P527 hair-box registration uses actual full-assembly pixels and the
    # independently supplied hair-only color. Landmark-free rear diagonal
    # target envelopes are interpolated from adjacent measured views.
    hviews={}
    for n in ("front","right_45","right","back","left","left_45","top","bottom"):
        k="assy/"+n;ar=np.asarray(Image.open(sr/k/"working_rgba.png").convert("RGBA"));fg=ar[:,:,3]>=128
        b=box(fg);x0,y0,x1,y1=b;hh=y1-y0;rgb=ar[:,:,:3].astype(np.float32)
        p=stage_faces.get(n)
        # Estimate skin from real face landmarks if available; otherwise
        # transfer the frontal source's sampled skin color, not a fixed hue.
        if n=="front":
            a0=np.clip(np.rint(p[4]).astype(int),0,[ar.shape[1]-1,ar.shape[0]-1])
            skincolor=rgb[a0[1],a0[0]].copy()
        d0=np.linalg.norm(rgb-haircolor,axis=2);d1=np.linalg.norm(rgb-skincolor,axis=2)
        region=fg&(d0<d1)
        if n not in ("top","bottom"):region[int(y0+.72*hh):]=False
        lab,count=ndi.label(region);cs=np.bincount(lab.ravel());cs[0]=0
        assert count and cs.max()>1000,"assembly hair region not observed"
        keep=cs>=max(1000,cs.max()*.05);keep[0]=False;region=keep[lab]
        hb=box(region)
        # Register using visible face landmarks only. Side/rear with no
        # detector use inherited front scale, as in original P527.
        anchors={}
        if p is not None and n in ("front","right_45","left_45","right","left"):
            anchors={"eye_L":p[[33,133,160,158,153,144]].mean(0).tolist(),"eye_R":p[[362,263,385,387,373,380]].mean(0).tolist(),"nose":p[1].tolist(),"mouth":p[[61,291]].mean(0).tolist()}
        hviews[n]={"hair_bbox_review_px":hb,"landmarks_review_px":anchors,"observed":True}
        del ar,rgb,fg,d0,d1,region,lab
    assert len(hviews["front"]["landmarks_review_px"])>=2
    for n,left,right in (("right_rear_45","right","back"),("left_rear_45","left","back")):
        hviews[n]={"hair_bbox_review_px":np.mean([hviews[left]["hair_bbox_review_px"],hviews[right]["hair_bbox_review_px"]],axis=0).tolist(),"landmarks_review_px":{},"observed":False,"method":"adjacent assembly envelope interpolation"}
    cfg={"character":c,"identity_sha256":identity,"semantic_approved":False,"views":hviews,"absent_accessories":sorted(missing&optional),"speech_review":{},"source_estimated":True}
    dump(asset/"hair-source-v2/assembly_registration.json",cfg)
    dump(out/"registration_audit.json",{"character":c,"slots":len(slots),"numeric_pass":len(qa["slots"]),"direction_mapping":mapping,"pose_evidence":poses,"cameras":cams,"ear_correlation":[x["template_correlation"] for x in profile["ears"].values()],"ears_semantic_verified":False,"hair_rear_diagonal_assembly_interpolated":True,"expressions":len(frames),"vowel_traces":len(profile["vowel_traces"]),"speech_source_available":False,"review_only":True,"releaseApproved":False})
    print("P562_REGISTERED_REVIEW",json.dumps({"character":c,"slots":len(slots),"views":len(mapping),"expressions":len(frames),"vowels":len(profile["vowel_traces"]),"hair_views":len(hviews),"semantic_approved":False}),flush=True)
if __name__=="__main__":main()
