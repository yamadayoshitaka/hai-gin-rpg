# V4 frontal image-only numerical mannequin fit (R14 successor candidate)

The starting model is a separately installed, protected **R12+ numeric common GLB**
with an embedded `extras.v4_numeric_schema.controls`. The verified local common
model is R12 (SHA256 `9c611f92a6f386d16de7307eb252b749ff630bc5f1149da4dbb51bb6f2f58e66`).
The exact V4 R14 common artifact was not recovered. No substitution is claimed to
be R14; this is a batch improvement using the known R12 schema and recovered R13
numeric solver/guards. Original image and common model are read-only.

## Installation and use

Use Python 3.11/3.12, Blender 4.3.2, compatible NumPy, SciPy, Pillow and MediaPipe
FaceMesh. If missing, install only in a separate venv using
`requirements-front-fit.txt`; existing working environments are preferred.
Install the verified common GLB once as `common.glb` beside this script, or set
`V4_COMMON_GLB` to its path. Do not commit private images or binaries by default.

```sh
python fit_front_image.py "/path/to/image.webp"
# Optional operation budget:
python fit_front_image.py "/path/to/image.png" --rounds 5 --per-round 100 --jobs 2
```

The only per-job input is the image. ChatGPT attachment materialization can supply
the file path directly (verified locally); no JSON needs to be submitted.
PNG/JPEG/WebP/BMP/TIFF, EXIF orientation, RGB normalization and size checks.
An unsupported, nonfrontal, multiface or undetectable input is explicitly
blocked. This is not a remote upload endpoint or a live GitHub Actions workflow.

## Processing

1. Preserve input digest; normalize a local copy. Require a single plausible
   near-frontal face. MediaPipe absence or failed detection cannot yield a score.
2. Read installed schema, permit only actual frontal morphs. Recovered classical
   features/morph-support least squares generate an optional starting vector,
   never the measurement or acceptance evidence. No image stretching or UV/skin
   projection in this geometry stage.
3. Apply signed numeric controls to real existing GLB morph weights, including
   attached nodes; preserve skeleton, base buffers, texture, and topology. Combined
   triangle-reversal/area and exterior-tooth guards limit/reject unsafe changes.
   Actual applied values are reported, not just proposed values.
4. Render exported GLB with hair hidden in Blender. Overlay uses similarity
   alignment in actual pixel units (portrait/square aspect preserved).
   Score is the minimum of eye, nose, mouth, contour regional mean agreements,
   each 1 minus mean landmark distance divided by reference eye-center distance.
   Target 0.95 AND worst point error at most 0.10 IPD. This is an engineering
   metric, not photorealism, identity, or guarantee of unseen anatomy.
5. Two independent signed trials can run concurrently. Retain only best GLB and
   diagnostics; record all attempted values and metrics. At most 5 rounds,
   at most 100 candidates per round (default 16 to save CPU). Stop early at
   target; shrink step, rotate axes between rounds; never autoapprove.
6. Audit structural accessors, skin weights, triangle/teeth guard, and final
   actual exported GLB. Reimport in Blender, compare actual shape keys, render
   final at 64 samples, re-score and save overlay. The final high-quality
   result, not an intermediate preview, determines the target status.

The hairline controls (height, both temples) already exist and are independently
identified but not optimized/scored in this bald test. Visible anatomical
hairline extraction, occlusion confidence and hair-on regression remain a
separate incomplete stage. Depth, ears, body, texture, lash density/contact,
hair coverage and animation need separate validation. A front photo cannot
reveal covered geometry. No formal approval or registry placement.

## Evidence / failure behavior

`--diagnostic-preview` explicitly allows an **unscored** starting-point GLB
and render when MediaPipe is missing. It returns exit 3; never a fake 95%.
`summary.json` documents protection, exact state and result. If geometry fails,
the batch fails closed. A scored target hit is review-only. All outputs are in
a newly created job directory; originals and prior jobs remain unchanged.

Local real test: supplied 12842.webp, 1536x1536, SHA256
`bd3cb7b96eb29ed45c4f951fdc34fcf83a8ad131308bb4e141fbf97f1024d082`.
13 geometry controls applied (plus one hair-brightness estimate excluded from
face fit); combined/lower-face safety scale 1.0, min triangle area ratio
0.8513236935, zero reversed triangles / exterior tooth probe. Actual GLB
98,505,552 bytes, 47 meshes, 383,236 triangles, 163 bones, internal structural
errors 0. Original model and image unchanged. MediaPipe was absent locally;
precise landmark score and real 95% regression remain **unverified**.
The classical support proxy RMS 49.46→23.57 px is not measured image similarity.

Blender reimport check on this actual output: 3,328 shape-key slots verified,
39 active slots, maximum absolute weight difference 2.2545e-8, none missing.
The R12/13 source is reused, not regenerated. Unit tests 12/12 plus the existing
landmark geometry contract passed locally. No GitHub Actions requested.
