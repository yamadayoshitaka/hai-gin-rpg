"""P272: prepare real landmarks for a new source-constrained Blender review.
Only source observations; inferred depth and camera calibration are not ground truth."""
import json,hashlib,zipfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import mediapipe as mp

root=Path("work/p272"); root.mkdir(parents=True,exist_ok=True)
b= b"".join((Path("face-source-transfer/p271")/f"iris-bald-{i}.bin").read_bytes() for i in range(7))
assert hashlib.sha256(b).hexdigest()=="1642ae994cc42e39a276c405ab8f125d5a6e99901ade0a26a8e75406945adce4"
(root/"bald.webp").write_bytes(b)
b=b"".join((Path("face-source-transfer/p272")/f"iris-sources-{i}.bin").read_bytes() for i in range(11))
assert hashlib.sha256(b).hexdigest()=="af3ed2f51dd9fdf3d52ccce98d73000d77297346cd3445288a63ebd293ea2acd"
(root/"source.zip").write_bytes(b)
with zipfile.ZipFile(root/"source.zip") as z:
    manifest=json.loads(z.read("manifest.json"))
    assert z.testzip() is None
    for f in manifest["files"]:
        data=z.read(f["path"])
        assert hashlib.sha256(data).hexdigest()==f["transferred_sha256"]
        dst=root/"source"/f["path"];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
angles=[0,45,90,180,270,315]
views=Image.open(root/"bald.webp").convert("RGB")
inputs={}
for i,a in enumerate(angles):
    im=views.crop((i%3*512,i//3*512,(i%3+1)*512,(i//3+1)*512))
    inputs[f"01_bald/{a}"]=im
for group in ["04_expression","05_viseme"]:
    for p in sorted((root/"source"/group).glob("*.webp")):
        inputs[f"{group}/{p.stem}"]=Image.open(p).convert("RGB")
report={}
with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1,refine_landmarks=True,min_detection_confidence=.55) as detector:
    for key,im in inputs.items():
        w,h=im.size
        a=detector.process(np.asarray(im))
        q=None
        if a.multi_face_landmarks:
            q=np.array([(p.x*w,p.y*h,p.z*w) for p in a.multi_face_landmarks[0].landmark])
            if not np.isfinite(q).all():q=None
        report[key]={"size":[w,h],"landmarks":None if q is None else q.tolist(),"detected":q is not None}
        if q is not None:
            dr=ImageDraw.Draw(im)
            for x,y,z in q[:468]:
                dr.ellipse((x-1,y-1,x+1,y+1),fill="cyan")
            f=root/"landmarks"/(key+".jpg");f.parent.mkdir(parents=True,exist_ok=True);im.save(f,quality=92)
assert report["01_bald/0"]["detected"],"Frontal detection required; no synthetic replacement"
(root/"landmarks.json").write_text(json.dumps(report))
print("Actual landmark detections",sum(x["detected"] for x in report.values()),"/",len(report))
