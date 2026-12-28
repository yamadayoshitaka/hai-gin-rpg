"""Fail-closed facial landmark detection and geometric comparison for V4.
Requires mediapipe FaceMesh (Apache-2.0), numpy and Pillow.
Coordinates are normalized to original image; no synthetic fallback.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw

POINTS = {
    "left_eye_inner": 133, "left_eye_outer": 33,
    "left_eye_upper": 159, "left_eye_lower": 145, "left_pupil": 468,
    "right_eye_inner": 362, "right_eye_outer": 263,
    "right_eye_upper": 386, "right_eye_lower": 374, "right_pupil": 473,
    "nose_bridge": 168, "nose_tip": 1,
    "nose_left": 98, "nose_right": 327,
    "mouth_left": 61, "mouth_right": 291,
    "lip_upper": 13, "lip_lower": 14, "mouth_center": 0,
    "chin": 152, "cheek_left": 234, "cheek_right": 454,
    "face_left": 127, "face_right": 356,
}
GROUPS = {
    "eyes": [k for k in POINTS if "eye" in k or "pupil" in k],
    "nose": [k for k in POINTS if "nose" in k],
    "mouth": [k for k in POINTS if "mouth" in k or "lip" in k],
    "contour": ["chin", "cheek_left", "cheek_right", "face_left", "face_right"],
}

class LandmarkFailure(RuntimeError):
    pass

def detect(path, point_ids=None):
    point_ids = POINTS if point_ids is None else point_ids
    try:
        import mediapipe as mp
    except ImportError as exc:
        raise LandmarkFailure("mediapipe is required; edge proxy is not a fallback") from exc
    rgb = np.asarray(Image.open(path).convert("RGB"))
    try:
        with mp.solutions.face_mesh.FaceMesh(
            static_image_mode=True, max_num_faces=2,
            refine_landmarks=True, min_detection_confidence=0.65
        ) as detector:
            result = detector.process(rgb)
    except (AttributeError, RuntimeError) as exc:
        raise LandmarkFailure("MediaPipe FaceMesh API unavailable or detection failed") from exc
    faces = result.multi_face_landmarks or []
    if len(faces) != 1:
        raise LandmarkFailure(f"Expected exactly one face, detected {len(faces)}")
    lm = faces[0].landmark
    if len(lm) <= max(point_ids.values()):
        raise LandmarkFailure("Refined iris landmarks missing")
    points = {name: [float(lm[idx].x), float(lm[idx].y)]
              for name, idx in point_ids.items()}
    if not all(np.isfinite(p).all() for p in points.values()):
        raise LandmarkFailure("Nonfinite landmark")
    if any(v < -0.02 or v > 1.02 for p in points.values() for v in p):
        raise LandmarkFailure("Landmark outside image")
    return points

def compare(reference, rendered):
    keys = list(POINTS)
    a = np.asarray([reference[k] for k in keys], dtype=float)
    b = np.asarray([rendered[k] for k in keys], dtype=float)
    # Eye midpoints establish similarity transform; shape loss is measured
    # only AFTER removing camera translation, in-plane roll and scale.
    anchors = ["left_eye_inner", "left_eye_outer",
               "right_eye_inner", "right_eye_outer"]
    src = np.asarray([rendered[k] for k in anchors])
    dst = np.asarray([reference[k] for k in anchors])
    sm, dm = src.mean(0), dst.mean(0)
    centered, target = src-sm, dst-dm
    u, _, vt = np.linalg.svd(centered.T @ target)
    diag = np.diag([1, np.linalg.det(u @ vt)])
    rotation = u @ diag @ vt
    denom = np.sum(centered**2)
    if denom < 1e-8:
        raise LandmarkFailure("Degenerate eye anchors")
    scale = float(np.sum((centered @ rotation)*target)/denom)
    if not 0.25 <= scale <= 4:
        raise LandmarkFailure("Implausible camera/face scale")
    transformed = (b-sm) @ rotation * scale + dm
    # Normalize by reference interocular distance for resolution independence.
    eye_l = (np.asarray(reference["left_eye_inner"])+reference["left_eye_outer"])/2
    eye_r = (np.asarray(reference["right_eye_inner"])+reference["right_eye_outer"])/2
    unit = float(np.linalg.norm(eye_l-eye_r))
    if unit < 0.02:
        raise LandmarkFailure("Reference interocular distance too small")
    error = np.linalg.norm(a-transformed, axis=1)/unit
    by_name = dict(zip(keys, map(float, error)))
    groups = {group: float(np.mean([by_name[k] for k in members]))
              for group, members in GROUPS.items()}
    return {"landmark_mean": float(np.mean(error)), "groups": groups,
            "per_point": by_name,
            "alignment": {"scale": scale, "rotation": rotation.tolist(),
                          "source_center": sm.tolist(), "target_center": dm.tolist()},
            "aligned_render": dict(zip(keys, transformed.tolist()))}

def overlay(reference_path, rendered_path, ref, result, output):
    canvas = Image.open(reference_path).convert("RGB")
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    for name, (x, y) in ref.items():
        xx, yy = int(x*w), int(y*h)
        draw.ellipse((xx-3, yy-3, xx+3, yy+3), fill=(0,255,0))
        rx, ry = result["aligned_render"][name]
        px, py = int(rx*w), int(ry*h)
        draw.ellipse((px-3, py-3, px+3, py+3), fill=(255,40,40))
        draw.line((xx,yy,px,py), fill=(255,220,0), width=1)
    canvas.save(output)
