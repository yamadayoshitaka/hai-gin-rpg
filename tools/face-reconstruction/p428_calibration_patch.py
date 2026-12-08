"""P428: register opposite silhouettes before mesh fitting, with traceable native coordinates."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
def replace(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new,1)
p=D/"p392_anatomical_fit.py";s=p.read_text()
s=replace(s,'    front=views["front"];h=front["h"];cx=front["cx"];top=front["top"]','''    # Opposite orthographic silhouettes must coincide after reflection.
    # Calibrate horizontal translation from source masks alone, before
    # landmark fitting. No image pixels, source hash or render gate change.
    import cv2
    R=256
    def refmask(v):
        k=1.24*v["h"]/R
        trans=(k,0,v["cx"]-k*R/2,0,k,v["top"]+v["h"]/2-k*R/2)
        return np.asarray(Image.fromarray(v["q"]["mask"].astype(np.uint8)*255).transform((R,R),Image.Transform.AFFINE,trans,Image.Resampling.NEAREST))>127
    def overlap(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
    pair_report={}
    for left,right in (("left90","right90"),("front","back")):
        va,vb=views[left],views[right]
        a=refmask(va);b=refmask(vb)[:,::-1].copy()
        baseline_pair=overlap(a,b);best_pair=baseline_pair;shift=0
        for dx in range(-30,31):
            moved=cv2.warpAffine(b.astype(np.uint8),np.float32([[1,0,dx],[0,1,0]]),(R,R),flags=cv2.INTER_NEAREST)>0
            value=overlap(a,moved)
            if value>best_pair:best_pair=value;shift=dx
        # Keep front landmark anchoring unchanged; split the profile
        # translation between the two native observation coordinate frames.
        shifts=(shift/2,shift/2) if left=="left90" else (0.,shift)
        old=[float(va["cx"]),float(vb["cx"])]
        for v,dx in zip((va,vb),shifts):
            d=float(dx*1.24/R)
            v["cx"]+=d*v["h"];v["left"]-=d;v["right"]-=d
        corrected=overlap(refmask(va),refmask(vb)[:,::-1])
        pair_report[left+"_"+right]={"before_iou":baseline_pair,"best_translation_iou":best_pair,"after_iou":corrected,"shift_256px":shift,"original_centers_px":old,"calibrated_centers_px":[float(va["cx"]),float(vb["cx"])],"translation_only":True,"source_pixels_changed":False,"jaccard_upper_bound_min_iou":(1+corrected)/2}
    A["p428_opposite_view_calibration"]=pair_report;save()
    print("P428_PAIR_CALIBRATION="+json.dumps(pair_report),flush=True)
    front=views["front"];h=front["h"];cx=front["cx"];top=front["top"]''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
p=D/"p392_detect_landmarks.py";s=p.read_text()
s=replace(s,'        if not hits:\n            results[name]', '''        # Detection-only reflection of THIS view, never substitute the
        # opposite image. Re-map landmark IDs and x to native coordinates.
        reflected=False
        if not hits and name in ("bald_left90","bald_right90"):
            canonical=np.array([[float(x) for x in line.split()[1:4]] for line in Path("work/p376-assets/canonical_face_model.obj").read_text().splitlines() if line.startswith("v ")])
            assert canonical.shape==(468,3)
            flipped=canonical.copy();flipped[:,0]*=-1
            mapping=np.argmin(((flipped[:,None,:]-canonical[None,:,:])**2).sum(axis=2),axis=1)
            # Anatomical bilateral pairs used by the visible-side fitter.
            for j,k in ((33,263),(133,362),(145,374),(159,386),(61,291)):
                mapping[j]=k;mapping[k]=j
            for j in (1,4,6,19,152,168,197,199):mapping[j]=j
            mapping=np.r_[mapping,[473,476,475,474,477,468,471,470,469,472]]
            for edge,pad in ((640,32),(896,64),(512,12),(1024,48),(1280,64),(768,20),(960,40)):
                ss=(edge-2*pad)/max(w,h);rw,rh=round(w*ss),round(h*ss);x0=(edge-rw)//2;y0=(edge-rh)//2
                pic=Image.new("RGB",(edge,edge),(43,43,45))
                pic.paste(ImageOps.mirror(im).resize((rw,rh),Image.Resampling.LANCZOS),(x0,y0))
                rr=detector.process(np.asarray(pic))
                if not rr.multi_face_landmarks:continue
                a=np.array([[(lm.x*edge-x0)*w/rw,(lm.y*edge-y0)*h/rh,lm.z*edge*w/rw] for lm in rr.multi_face_landmarks[0].landmark])
                if len(a)!=478 or not np.isfinite(a).all():continue
                a=a[mapping];a[:,0]=(w-1)-a[:,0]
                if np.ptp(a[:468,0])<w*.12 or np.ptp(a[:468,1])<h*.12:continue
                hits.append(a);reflected=True
        if not hits:
            results[name]''')
s=replace(s,'"depth_note":"network relative z, not measured depth"','"depth_note":"network relative z, not measured depth","detection_on_reflected_same_native_image":reflected')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P428 source-only opposite-view calibration and same-image reflected detection installed")
