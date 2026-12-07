"""P380 local image measurements for expression, viseme and hair registration."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import mediapipe as mp
native=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
names=["bald_front","bald_left45","bald_left90","bald_right90","hair_front","hair_left45","hair_left90","hair_right90"]+["expr_"+n for n in ("joy","anger","sadness","fun","surprise","confusion","shy","resolve")]+["viseme_"+n for n in "AIUEO"]
result={}
with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.30) as det:
    for name in names:
        im=Image.open(native/(name+".png")).convert("RGB");w,h=im.size;hits=[]
        for edge,pad in ((640,24),(896,48),(512,12),(1024,48),(1280,64)):
            scale=(edge-2*pad)/max(w,h);rw,rh=round(w*scale),round(h*scale);x0=(edge-rw)//2;y0=(edge-rh)//2
            pic=Image.new("RGB",(edge,edge),(42,42,45));sample=im.resize((rw,rh),Image.Resampling.LANCZOS);sample=sample.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.UnsharpMask(radius=1.4,percent=80,threshold=3)) if edge>=1024 else sample;pic.paste(sample,(x0,y0))
            r=det.process(np.asarray(pic))
            if r.multi_face_landmarks:
                a=np.array([[(v.x*edge-x0)*w/rw,(v.y*edge-y0)*h/rh,v.z*edge*w/rw] for v in r.multi_face_landmarks[0].landmark])
                if len(a)==478 and np.isfinite(a).all():hits.append(a)
        result[name]={"detected":bool(hits),"size":[w,h],"trials":len(hits)}
        if hits:
            a=np.median(np.stack(hits),axis=0)
            path=Path("work/p398_input_restore")/(name+"_geometry4k.jpg")
            if name.startswith(("expr_","viseme_")) and path.is_file():
                high=Image.open(path).convert("RGB");restored=[]
                for edge,pad in ((896,48),(1280,64)):
                    scale=(edge-2*pad)/max(w,h);rw,rh=round(w*scale),round(h*scale);x0=(edge-rw)//2;y0=(edge-rh)//2
                    pic=Image.new("RGB",(edge,edge),(42,42,45));pic.paste(high.resize((rw,rh),Image.Resampling.LANCZOS),(x0,y0))
                    r=det.process(np.asarray(pic))
                    if r.multi_face_landmarks:
                        q=np.array([[(v.x*edge-x0)*w/rw,(v.y*edge-y0)*h/rh,v.z*edge*w/rw] for v in r.multi_face_landmarks[0].landmark])
                        if len(q)==478 and np.isfinite(q).all():restored.append(q)
                if restored:
                    q=np.median(np.stack(restored),axis=0)
                    critical=[61,291,0,17,13,14,152,172,136,150,149,176,148,377,400,378,379,365,397]
                    drift=np.linalg.norm(q[critical,:2]-a[critical,:2],axis=1)
                    ok=bool(np.quantile(drift,.95)<=max(1.5,h*.018))
                    result[name]["restoration_check"]={"native_critical_p95_px":float(np.quantile(drift,.95)),"accepted":ok,"native_reference_preserved":True}
                    if ok:a=.65*a+.35*q
                else:result[name]["restoration_check"]={"accepted":False,"reason":"no restored landmarks"}
            result[name]["points"]=a.tolist()
            vis=im.resize((w*3,h*3));d=ImageDraw.Draw(vis)
            for x,y,z in a:d.ellipse((x*3-1,y*3-1,x*3+1,y*3+1),fill=(70,230,190))
            vis.save(out/(name+"_landmarks.jpg"),quality=92)
(out/"action_source_landmarks.json").write_text(json.dumps(result,indent=2))
print("P380 detections", {n:v["detected"] for n,v in result.items()},flush=True)
