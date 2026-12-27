#!/usr/bin/env python3
"""Extract measurable 2D face proportions using optional MediaPipe FaceMesh.
Requires pip-installed mediapipe and opencv-python; no synthetic landmark fallback.
"""
import argparse,json,math
from pathlib import Path

def dist(a,b):
    return math.hypot(a[0]-b[0],a[1]-b[1])
def ratios(points):
    """FaceMesh indices; ratios normalized by cheekbone width, no depth inference."""
    def p(i):
        if i not in points:raise ValueError("Missing landmark "+str(i))
        x,y=points[i]
        if not (math.isfinite(x) and math.isfinite(y)):raise ValueError("Nonfinite landmark")
        return (x,y)
    width=dist(p(234),p(454))
    if width<=1e-6:raise ValueError("Zero face width")
    return {
      "nose_width_ratio":dist(p(98),p(327))/width,
      "nose_length_ratio":dist(p(168),p(2))/width,
      "mouth_width_ratio":dist(p(61),p(291))/width,
      "upper_lip_ratio":dist(p(0),p(13))/width,
      "lower_lip_ratio":dist(p(14),p(17))/width,
      "eye_spacing_ratio":dist(p(133),p(362))/width,
      "eye_height_ratio":(dist(p(159),p(145))+dist(p(386),p(374)))/(2*width),
      "chin_length_ratio":dist(p(17),p(152))/width,
      "ear_height_ratio":None
    }
def detect(image):
    try:
        import cv2, mediapipe as mp
    except ImportError as e:raise RuntimeError("Install mediapipe and opencv-python for automatic detection") from e
    img=cv2.imread(str(image))
    if img is None:raise ValueError("Unreadable image")
    if not hasattr(mp,"solutions") or not hasattr(mp.solutions,"face_mesh"):
        raise RuntimeError("MediaPipe FaceMesh API unavailable; install compatible version")
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=2,refine_landmarks=True,min_detection_confidence=.65) as fm:
        result=fm.process(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
    if not result.multi_face_landmarks:raise ValueError("No detectable face; manual landmark entry required")
    if len(result.multi_face_landmarks)!=1:raise ValueError("Multiple faces; select a single-face reference")
    return {i:(v.x,v.y) for i,v in enumerate(result.multi_face_landmarks[0].landmark)}
def main():
    p=argparse.ArgumentParser();p.add_argument("--image",required=True);p.add_argument("--out",required=True);p.add_argument("--landmarks-json")
    a=p.parse_args()
    pts={int(k):v for k,v in json.loads(Path(a.landmarks_json).read_text()).items()} if a.landmarks_json else detect(Path(a.image))
    values={k:v for k,v in ratios(pts).items() if v is not None}
    result={"method":"2d_mediapipe_face_mesh" if not a.landmarks_json else "provided_2d_landmarks","measurements":values,"approved":False,"limitations":["2D perspective/pose affects ratios","No ear or hair measurements","No texture/3D identity inference"]}
    Path(a.out).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":main()
