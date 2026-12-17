# CPU face landmark adapter (DEV)
Use a separate Python 3.12 venv. This adapter does not change the existing reconstruction or publication workflows.
```sh
python -m venv .face-venv
. .face-venv/bin/activate
pip install -r requirements-face.txt
curl -fL https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task -o face_landmarker.task
echo '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff  face_landmarker.task' | sha256sum -c -
python auto_face_landmarks.py reina_head_fit_validation/source.webp face_landmarker.task out/reina --crop 20 87 243 330 --baseline-glb ../../head-master-v1/assets/reina/reina_head_master.glb
python auto_face_landmarks.py /path/to/altea.png face_landmarker.task out/altea --crop 1132 4 1477 655 --baseline-glb ../../head-master-v1/assets/reina/reina_head_master.glb
```
Run from step2. Crop is native-pixel XYXY, optional for single-face images. For sheets choose exactly one face. Source is never resized on disk. Native coordinates are preserved; inferred occluded points are not observations. The 478 points and 2D distances are saved to landmarks.json. Only explicitly frontal views with basic geometry checks can feed the existing measure_head_landmarks.py adapter. If a baseline GLB is supplied, target.json, baseline.json and image_measurements.json are produced for the existing head_fit.py/build_head_candidate.py interface. No physical scale, independent iris-spacing fit, depth, hair volume, ear shape or lip volume is inferred. Exit 2 means not eligible for fitting (including back/profile). A successful detection is not a verified fit. Do not promote partial candidates automatically.
See face_landmark_validation.json for two original-image CPU runs and profile/back failures. Altea source retained in Library, not bundled. No new GLB or deployment performed.
