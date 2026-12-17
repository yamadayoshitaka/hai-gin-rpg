# Source-relative frontal eye fit
After running auto_face_landmarks.py with --baseline-glb for both sources, use:
```sh
python fit_face_reference.py ../../head-master-v1/assembly.json out/altea out/reina reina_head_fit_validation/source.webp out/altea_fit
cp -r ../../head-master-v1/reference out/altea_fit/reference
blender -b -t 4 --python-exit-code 1 -P ../../head-master-v1/build.py -- out/altea_fit/assembly.json out/altea_fit/generated --no-render
blender -b -t 4 --python-exit-code 1 -P render_fit_review.py -- out/altea_fit/generated/reina_head_master.glb out/altea_fit/review
```
Eye aperture control uses corresponding 2D relative measurements, not physical dimensions. The reference image must be the source of the supplied master, and the model must match. The existing lip width fit remains intact. This assumes baseline eye geometry approximates its reference; does not establish source-to-render error. Nine other shape parameters remain missing. Inherited hair, skin and material are not Altea-specific. Candidate only, no automatic registration.
