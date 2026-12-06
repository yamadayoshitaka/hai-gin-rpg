"""Detect matching landmarks on the actual generic Blender render."""
import sys,json
from pathlib import Path
import mediapipe as mp
import numpy as np
from PIL import Image,ImageDraw
p=Path(sys.argv[1]);out=Path(sys.argv[2]);im=Image.open(p).convert("RGB");w,h=im.size
hits=[]
with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.3) as detector:
    for edge in (768,1024,512):
        r=detector.process(np.asarray(im.resize((edge,edge),Image.Resampling.LANCZOS)))
        if r.multi_face_landmarks:
            a=np.array([[v.x*w,v.y*h] for v in r.multi_face_landmarks[0].landmark])
            if len(a)>=468 and np.isfinite(a).all():hits.append(a)
result={"detected":bool(hits),"trials":len(hits)}
if hits:
    a=np.median(np.stack(hits),axis=0);result["points"]=a.tolist()
    d=ImageDraw.Draw(im)
    for x,y in a:d.ellipse((x-1,y-1,x+1,y+1),fill=(65,240,190))
    im.save(out.parent/"generic_landmarks_review.jpg",quality=95)
out.write_text(json.dumps(result,indent=2))
