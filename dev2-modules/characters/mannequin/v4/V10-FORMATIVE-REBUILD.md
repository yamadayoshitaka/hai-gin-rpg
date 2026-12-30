# V10 — reference-independent anatomical correction and actual-render projection

User's original image similarity gate is not asserted. No source portrait is used,
no new original regression rounds are consumed. Work from the exact *editable*
V9 GLB, protected Dense V4 GLB and V7 local master, as regenerated in
`V9-FORMATIVE-REBUILD.md`. Use new destination paths. No ZIP required.
Reuse existing Python / NumPy / SciPy / Pillow / Blender 4.3.2 installation and
the user's existing embedded material atlas. No third-party face or hair assets added.

## Rebuild

From `dev2-modules/characters/mannequin/v4/`:

```sh
# V9 is the V9 rebuild directory; OUT is a new output directory.
mkdir -p "$OUT"
python numeric/formative_dispatch_v10.py catalog "$V9/neutral_v8_editable.glb" "$V9/dense_common.glb" "$V9/v7_master.json" "$OUT/catalog.json"
python numeric/formative_dispatch_v10.py run "$V9/neutral_v8_editable.glb" "$V9/dense_common.glb" "$V9/v7_master.json" evidence/v10_formative_profile.json "$OUT/V10_editable.glb" "$OUT/integrated_receipt.json"
python numeric/audit_formative_v10.py "$V9/neutral_v8_editable.glb" "$OUT/V10_editable.glb" "$OUT/audit.json"
python numeric/prepare_v10_collision_fixture.py "$V9/neutral_v8_editable.glb" "$OUT/V10_editable.glb" "$OUT/collision.npz"
blender -b -t 2 -P audit_local_collision_v10.py -- "$OUT/collision.npz" "$OUT/collision.json"
python numeric/compact_review_glb.py "$V9/neutral_v8_editable.glb" "$OUT/neutral_review.glb" "$OUT/neutral_review.json"
python numeric/compact_review_glb.py "$OUT/V10_editable.glb" "$OUT/SILVER_REIGN_V10_anatomical_review.glb" "$OUT/compact.json"
blender -b -t 2 -P audit_pose_v10.py -- "$OUT/SILVER_REIGN_V10_anatomical_review.glb" "$OUT/pose.json"
V10_V9_INPUTS="$V9" V10_EYE_LIP_FIXTURE="$V9/neutral_v8_editable.glb" V10_HAIR_FIXTURE="$V9/neutral_v8_editable.glb" V10_NEUTRAL_GLB="$V9/neutral_v8_editable.glb" PYTHONPATH=numeric python -m unittest -v test_formative_dispatch_v10 test_eye_lip_formative_v10 test_hair_formative_v10 test_nose_brow_formative_v10
blender -b -t 3 -P render_anatomical_review_v10.py -- "$OUT/neutral_review.glb" "$OUT/baseline_face.png" --focus face --hide-hair --size 1024 --samples 64 --threads 3
blender -b -t 3 -P render_anatomical_review_v10.py -- "$OUT/SILVER_REIGN_V10_anatomical_review.glb" "$OUT/after_face.png" --focus face --hide-hair --size 1024 --samples 64 --threads 3
# Repeat for before/after head, oblique, side, back with --focus head
# --yaw 0,45,90,180 --size 768 --samples 64 --threads 3,
# with hair visible. Name files before_head.png etc / after_head.png etc.
python make_formative_comparison_v10.py "$OUT" "$OUT" "$OUT"
```

## Projection proposal

The numeric route includes every enumerated V9 key plus V10 sections/material.
The following is a **synthetic** target generated from mannequin data; it is not
a new original portrait regression. Render-based RGB ROI RMSE is not human likeness.

```sh
python numeric/material_depth_v10.py "$V9/neutral_v8_editable.glb" "$OUT/target_optics.glb" "$OUT/target_optics.json"
python numeric/projection_probe_v10.py "$V9/neutral_v8_editable.glb" "$V9/dense_common.glb" "$V9/v7_master.json" evidence/v10_optics_probe_profile.json depth_material:eye.roughness_factor "$OUT/target_optics.glb" "$OUT/target_optics.json" "$OUT/optics_probe" --step .5 --focus eyes
```

This compares actual renders of three values using fixed cameras. A rejected
candidate or near-flat visual residual remains unapproved. The first measured
probe used the prior V10 material-only fixture (its SHA is retained in the
receipt); current code adds a zero-strength skin-normal guard and clone-aware
eye optics, so identical target bytes are not promised across these revisions.
The real original calibration, occlusion, all-ID rendered effects and full
combination / motion / LOD / Pixel 8a gates are outstanding.

## Scope and failure history

The V10 corrective targets preserve indexed topology and old weights/UVs.
They reconstruct cross-sections and contacts; they are not a new retopology.
Intermediate stronger hair root-spread was visually rejected. A subsequent
integrated BVH pass found two new same-strand triangle pair candidates; selected
acute thin distal bends are protected generically and the final candidate is
re-tested. Existing nonadjacent overlaps remain tracked, not discarded.
Full interstrand/body contact and protected reference likeness remain unapproved.
