"""Extract face landmarks from a registered image crop using a supplied model.
Model provenance and license must be reviewed before production use.
"""
import argparse
import hashlib
import json
from pathlib import Path

def detect(image_path, model_path, expected_model_sha256):
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    model = Path(model_path).read_bytes()
    if hashlib.sha256(model).hexdigest() != expected_model_sha256.lower():
        raise ValueError("model digest mismatch")
    options = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_buffer=model, delegate=python.BaseOptions.Delegate.CPU),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=2,
        min_face_detection_confidence=.7,
        min_face_presence_confidence=.7)
    image = mp.Image.create_from_file(str(image_path))
    with vision.FaceLandmarker.create_from_options(options) as detector:
        result = detector.detect(image)
    if len(result.face_landmarks) != 1:
        raise ValueError("expected exactly one face")
    return {
        "imageSha256": hashlib.sha256(Path(image_path).read_bytes()).hexdigest(),
        "modelSha256": expected_model_sha256.lower(),
        "width": image.width, "height": image.height,
        "landmarks": {str(i): [p.x,p.y,p.z] for i,p in enumerate(result.face_landmarks[0])},
        "confidencePolicy": "Per-point confidence unavailable; require reviewed weights before metric fitting",
        "reviewRequired": True
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("model")
    p.add_argument("model_sha256")
    p.add_argument("output")
    a = p.parse_args()
    report = detect(a.image,a.model,a.model_sha256)
    Path(a.output).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
