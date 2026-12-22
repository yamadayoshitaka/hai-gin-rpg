"""CPU-only MediaPipe face landmarks; native-pixel coordinates, no metric inference."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

PAIRS = {"iris_spacing": (468,473), "mouth_width": (61,291),
         "eye_image_left_width": (33,133), "eye_image_right_width": (362,263),
         "eye_image_left_opening": (159,145), "eye_image_right_opening": (386,374),
         "visible_face_width": (234,454), "visible_face_height": (10,152),
         "nose_to_chin": (1,152), "lip_visible_height": (0,17)}
NAMED = {"iris_image_left":468, "iris_image_right":473,
         "mouth_image_left":61, "mouth_image_right":291,
         "nose_tip":1, "chin":152}
UNOBSERVED = ["skull_depth", "hidden_skull", "ears", "hair", "neck",
              "nose_projection_m", "lip_volume_m3", "hair_volume_m3"]

def extract(image, crop, model, view="front"):
    with Image.open(image) as im:
        size = list(im.size)
        if crop is None:
            crop = [0,0,*size]
        x,y,r,b = crop
        if not (0 <= x < r <= size[0] and 0 <= y < b <= size[1]):
            raise ValueError("crop outside native image")
        rgb = im.convert("RGB").crop(crop)
    # Uniform scaling for inference only; map back to original pixels.
    factor = min(4., 1024/max(rgb.size))
    rgb = rgb.resize(tuple(max(1, round(v*factor)) for v in rgb.size), Image.Resampling.LANCZOS)
    options = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=str(model),
            delegate=python.BaseOptions.Delegate.CPU),
        running_mode=vision.RunningMode.IMAGE, num_faces=2,
        min_face_detection_confidence=.5, min_face_presence_confidence=.5)
    with vision.FaceLandmarker.create_from_options(options) as detector:
        result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                                         data=np.asarray(rgb)))
    report = {"sha256":hashlib.sha256(image.read_bytes()).hexdigest(),
              "image_size":size,"crop_xyxy":crop,"view":view,
              "model_sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
              "mediapipe_version":mp.__version__,"delegate":"CPU",
              "face_count":len(result.face_landmarks),
              "method":"mediapipe_face_landmarker_v1_native_pixels",
              "inference_size":list(rgb.size),"unobserved":UNOBSERVED,
              "metric_scale_verified":False,"auto_approve":False}
    if len(result.face_landmarks)!=1:
        return dict(report,status="rejected",reason="expected exactly one face")
    points = result.face_landmarks[0]
    if len(points)!=478:
        return dict(report,status="rejected",reason="expected 478 landmarks")
    coords = [[x+p.x*(r-x),y+p.y*(b-y)] for p in points]
    if not all(math.isfinite(v) for pt in coords for v in pt):
        return dict(report,status="rejected",reason="nonfinite landmarks")
    named = {k:coords[i] for k,i in NAMED.items()}
    distances = {k:math.dist(coords[a],coords[b]) for k,(a,b) in PAIRS.items()}
    left,right=sorted((named["iris_image_left"],named["iris_image_right"]))
    ml,mr=sorted((named["mouth_image_left"],named["mouth_image_right"]))
    named.update(iris_image_left=left,iris_image_right=right,mouth_image_left=ml,mouth_image_right=mr)
    valid = all(x<=p[0]<r and y<=p[1]<b for p in named.values())
    # Reject obviously degenerate or strongly asymmetric eye geometry for fitting.
    eye_widths=[distances["eye_image_left_width"],distances["eye_image_right_width"]]
    symmetry = min(eye_widths)/max(eye_widths) if max(eye_widths)>0 else 0
    fit_ready = view=="front" and valid and symmetry>=.55 and right[0]-left[0]>=5 and mr[0]-ml[0]>=3
    return dict(report,status="detected",landmark_count=len(coords),landmarks_native_px=coords,
                native_pixels=named,distances_px=distances,eye_width_symmetry=symmetry,
                fit_ready=fit_ready,fit_reason=None if fit_ready else "non-frontal or invalid geometry",
                notes="Model predictions, including occluded points; not independently annotated ground truth. No physical scale or true depth inferred.")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("image",type=Path);p.add_argument("model",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--crop",nargs=4,type=int);p.add_argument("--view",choices=["front","left","right","back","oblique"],default="front")
    p.add_argument("--baseline-glb",type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    report=extract(args.image,args.crop,args.model,args.view)
    (args.output/"landmarks.json").write_text(json.dumps(report,indent=2)+"\n")
    if args.baseline_glb and report.get("fit_ready"):
        from measure_head_landmarks import measure
        for name,value in zip(("target","baseline","image_measurements"),measure(args.image,args.baseline_glb,report)):
            (args.output/(name+".json")).write_text(json.dumps(value,indent=2)+"\n")
    return 0 if report.get("fit_ready") else 2

if __name__=="__main__":
    raise SystemExit(main())
