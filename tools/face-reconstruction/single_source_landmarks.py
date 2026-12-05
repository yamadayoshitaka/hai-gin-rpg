"""One original image -> landmark observations. No additional image API.
This is a single-view inference, not multiview source recovery."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageOps
import numpy as np
import cv2
import mediapipe as mp
from scipy.spatial import Delaunay
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
raw=ImageOps.exif_transpose(Image.open(src)).convert("RGB");w,h=raw.size
assert min(w,h)>=512
raw.save(out/"original.png")
audit={"source_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"input_image_count":1,"source_dimensions":[w,h],"api_calls":0,"attempts":[],"camera_calibrated":False,"independent_side_back_references":False}
def save():(out/"intake.json").write_text(json.dumps(audit,indent=2))
save()
crops=[(0,0,w,h),(0,0,w,round(h*.6)),(round(w*.15),0,round(w*.85),round(h*.55)),(round(w*.2),0,round(w*.8),round(h*.4))]
best=None
for box in crops:
    pic=raw.crop(box);p=np.asarray(pic.resize((768,768)))
    for conf in (.5,.25):
        with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=conf) as fm:
            result=fm.process(p)
        ok=bool(result.multi_face_landmarks)
        audit["attempts"].append({"crop":box,"confidence_threshold":conf,"detected":ok});save()
        if ok:
            pts=np.array([[v.x*(box[2]-box[0])+box[0],v.y*(box[3]-box[1])+box[1],v.z*(box[2]-box[0])] for v in result.multi_face_landmarks[0].landmark])
            if np.all(np.isfinite(pts)) and len(pts)==478:
                best=pts;break
    if best is not None:break
if best is None:
    audit["status"]="NO_LANDMARKS";save();raise SystemExit("No reliable face landmark detection in source")
oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
points=best[:468,:2];poly=points[oval].astype(np.float32)
# 2D triangulation of observed image landmarks only. Geometry is constructed in Blender.
tris=[list(map(int,t)) for t in Delaunay(points).simplices if cv2.pointPolygonTest(poly,tuple(map(float,points[t].mean(0))),False)>=0]
assert len(tris)>650
audit.update(status="LANDMARKS_INFERRED",landmarks=best.tolist(),oval=oval,triangles=tris,landmark_count=len(best),face_bounds=[float(points[:,0].min()),float(points[:,1].min()),float(points[:,0].max()),float(points[:,1].max())],detector="MediaPipe FaceMesh monocular inference; z is estimated, not measured")
save()
img=np.asarray(raw).copy()
for a,b in mp.solutions.face_mesh.FACEMESH_TESSELATION:
    cv2.line(img,tuple(np.rint(points[a]).astype(int)),tuple(np.rint(points[b]).astype(int)),(95,195,230),1)
Image.fromarray(img).save(out/"source_landmarks.jpg",quality=94)
print("ONE IMAGE LANDMARK AUDIT",json.dumps({k:v for k,v in audit.items() if k not in ("landmarks","triangles")}))
