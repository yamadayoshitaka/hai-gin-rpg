# Reina STEP 2 – head master integration candidate

Run on CPU with the existing head-master-v1 build.py (unchanged, blob 6a53c42ea94539312f3c60010487aff5c77bac5b). The baseline GLB blob is 9e1074ee4389a677c7f6894af7c180bdfbed1949 (retrieve from prior DEV head-master output). No external AI API is used.

From the repository root (Python + Pillow, Blender with NumPy, four CPU threads):

```sh
S=tools/universal-model-studio-v1/step2
R=$S/reina_head_fit_validation
python "$S/measure_head_landmarks.py" "$R/source.webp" /path/to/baseline.glb "$R/landmarks.json" /tmp/reina-measure
python "$S/build_head_candidate.py" /tmp/reina-measure/target.json /tmp/reina-measure/baseline.json /tmp/reina-candidate --allow-partial
python tools/head-master-v1/verify.py /tmp/reina-candidate/generated
python "$S/compare_head_candidate.py" "$R/source.webp" /tmp/reina-candidate/generated/review /tmp/reina-comparison.jpg
```

Only the lip width is fitted (relative to baseline iris spacing). Native pixel endpoints were manually observed; the metric scale is not known. The conservative ±2px endpoint uncertainty is not a statistical confidence interval and the observed correction is smaller than worst-case measurement uncertainty. No other values are claimed as measured. Existing master defaults remain unchanged for missing dimensions. Without --allow-partial the wrapper still rejects incomplete measurements; an explicit partial candidate with accepted dimensions is never approved automatically.

The comparison uses the actual reimported GLB, not an illustrative rendering. The four source panels are from the full-body row, independently framed. It is a qualitative diagnostic only. Visible quality is not accepted: disconnected-looking hair strands, straight side locks, profile and facial proportions need further work. No master registration or deployment.
