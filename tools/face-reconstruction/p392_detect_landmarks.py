"""Local MediaPipe inference on the existing 34-cell sheet. No image generation."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import mediapipe as mp
native=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
names=["bald_front","bald_left45","bald_left90","bald_right90","bald_right45","hair_front","hair_left45","identity"]
results={}
with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.35) as detector:
    for name in names:
        im=Image.open(native/(name+".png")).convert("RGB");w,h=im.size
        # Pad and rescale while retaining exact native coordinate transform.
        hits=[]
        for edge,pad in ((640,32),(896,64),(512,12),(1024,48),(1280,64)):
            s=(edge-2*pad)/max(w,h);rw,rh=round(w*s),round(h*s)
            x0=(edge-rw)//2;y0=(edge-rh)//2
            pic=Image.new("RGB",(edge,edge),(43,43,45));sample=im.resize((rw,rh),Image.Resampling.LANCZOS);sample=sample.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.UnsharpMask(radius=1.4,percent=80,threshold=3)) if edge>=1024 else sample;pic.paste(sample,(x0,y0))
            r=detector.process(np.asarray(pic))
            if not r.multi_face_landmarks:continue
            a=np.array([[(lm.x*edge-x0)*w/rw,(lm.y*edge-y0)*h/rh,lm.z*edge*w/rw] for lm in r.multi_face_landmarks[0].landmark])
            if len(a)!=478 or not np.isfinite(a).all():continue
            if np.ptp(a[:468,0])<w*.12 or np.ptp(a[:468,1])<h*.12:continue
            hits.append(a)
        if not hits:
            results[name]={"detected":False,"native_size":[w,h]};continue
        a=np.median(np.stack(hits),axis=0);spread=np.median(np.linalg.norm(np.stack(hits)[:,:,:2]-a[None,:,:2],axis=2))
        results[name]={"detected":True,"native_size":[w,h],"points":a.tolist(),"trials":len(hits),"median_repeatability_px":float(spread),"depth_note":"network relative z, not measured depth"}
        vis=im.resize((w*4,h*4));d=ImageDraw.Draw(vis)
        for i,(x,y,z) in enumerate(a):
            rr=3 if i<468 else 5;d.ellipse((x*4-rr,y*4-rr,x*4+rr,y*4+rr),fill=(70,230,190) if i<468 else (255,180,70))
        vis.save(out/(name+"_landmarks.jpg"),quality=95)
(out/"landmarks.json").write_text(json.dumps(results,indent=2))
print("detected", {n:v["detected"] for n,v in results.items()},flush=True)
