"""Automatic source anchor extraction; no inferred hidden landmarks."""
import json
from pathlib import Path
import cv2
import numpy as np
import mediapipe as mp
from common_registration import register
ANCHORS={"nose_tip":1,"nose_bridge":168,"chin":152,"mouth_left":61,"mouth_right":291,"eye_left_inner":133,"eye_right_inner":362,"eye_left_outer":33,"eye_right_outer":263}
VISIBLE={"front":set(ANCHORS),"front_left":{"nose_tip","nose_bridge","chin","mouth_left","eye_left_inner","eye_left_outer"},"front_right":{"nose_tip","nose_bridge","chin","mouth_right","eye_right_inner","eye_right_outer"}}
def extract(cells,out,world_anchors=None):
    records=[]; failures=[]
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.7) as detector:
        for c in cells:
            if not c.get("geometry_reference"): continue
            direction=c.get("direction")
            if c["group"]=="hair" or direction not in VISIBLE:
                failures.append({"id":c["id"],"reason":"visible common anchors unavailable"}); continue
            image=cv2.imread(c["processed_file"])
            if image is None:
                failures.append({"id":c["id"],"reason":"image unreadable"}); continue
            h,w=image.shape[:2]
            ratio=min(1.,1024/max(h,w))
            sample=cv2.resize(image,(round(w*ratio),round(h*ratio)),interpolation=cv2.INTER_AREA)
            result=detector.process(cv2.cvtColor(sample,cv2.COLOR_BGR2RGB))
            if not result.multi_face_landmarks:
                failures.append({"id":c["id"],"reason":"face detection failed"}); continue
            pts=result.multi_face_landmarks[0].landmark
            anchors={n:[float(pts[i].x*w),float(pts[i].y*h)] for n,i in ANCHORS.items() if n in VISIBLE[direction] and 0<=pts[i].x<=1 and 0<=pts[i].y<=1}
            rec={"id":c["id"],"group":c["group"],"direction":direction,"anchors":anchors}
            if world_anchors:
                try:
                    fit=register(direction,anchors,world_anchors)
                    rec["calibration"]={k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in fit.items()}
                except ValueError as exc: failures.append({"id":c["id"],"reason":str(exc)})
            records.append(rec)
    report={"records":records,"failures":failures,"calibration_gate":bool(world_anchors and not failures and records and all(r.get("calibration",{}).get("calibration_gate") for r in records))}
    Path(out).write_text(json.dumps(report,indent=2))
    return report
