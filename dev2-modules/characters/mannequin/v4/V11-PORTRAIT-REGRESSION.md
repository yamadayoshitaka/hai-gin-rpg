# V11 visible-front numeric portrait profile — 12842 evidence, not approved

The user authorized a separate maximum five-pass original-image adaptation
frame after V10. Preserve the old 7/10 additional portrait regression history
and round-5 best; do not reset or overwrite any older model, record or profile.
V10 editable 9ff052dc… and V10 frozen review e17a89b4… were unchanged.
The V11 profile is for a character, NOT the mannequin base. The generic code
accepts any compatible V10 mesh and target file of corresponding visible 2D
marks; actual fit on a distinct portrait has not been demonstrated.

## Replay without reference or regression

From the mannequin/v4 directory, with the already-built editable V10 GLB:

```sh
python numeric/export_portrait_profile_v11.py V10_editable.glb \
  evidence/v11_12842_character_profile.json V11_12842_editable.glb editable_receipt.json
```

This retains all old buffers/attributes, 163 bones, skin matrices, inactive
controls and morph weights, and appends sparse numeric morph targets. The
reported compact review and regenerated editable output agree on effective
positions to 7.11e-15 m; exact floating-point bit-for-bit equality is not claimed.
The registry has 65 local profile controls (32 eye/lip, 23 nose/brow, 10 hair).
The source code is independent of 12842; the trace target and fitted values are
separately versioned. No external artwork or copied portrait pixels are used.

## Reproducible diagnostic

```sh
python numeric/portrait_fit_v11.py V10_anatomical_review.glb \
  evidence/v11_12842_target.json NEW_OUTPUT_DIRECTORY --rounds 5
```

Only run with a NEW explicitly authorized original regression allocation.
The original run used the eye vertical low limit -3.5 mm; endpoint testing
showed two failed negative endpoints, so after the five passes that bound was
tightened to -3.0 mm and both negative half/full samples rechecked. All saved
selected values lie in the new bounds. Rerunning search can change its
trajectory; exact reproducibility of the saved final numeric profile uses
the replay command, not a second search. C++ compiler needed for the small
orthographic depth rasterizer; no network installs. Render the GLB with
render_anatomical_review_v10.py. Source alignment is fixed across all passes.

Scoring: eye aperture, existing texture UV iris/pupil visibility and actual
brow fibers are computed from depth-tested triangles. Visible forehead is
actual exposed skin between hair; the lip/nose trace is a hand-marked
barycentric skin-surface proxy, not pixel-perfect segmentation. Manually
traced 2D source contours and approximate iris/pupil radius are not a formal
MediaPipe or perceptual similarity score. Occluded left brow and hidden roots,
depth and side anatomy are not observed from the original.

Five passes all produce actual GLB; 56 front-observable derivative probes on
passes 1,2,4; 5 line-search safety trials max per pass. R3 rejected by optimizer.
R1–R5 all failed independent distal R-fringe/head contact gate: +29 / +182 /
+186 / +188 / +189 new contact strands. Final safety rollback reverts *only*
the four R.fringe controls to the exact original defaults, without any new
portrait optimization. Re-measures final: 70.0% 5-region IoU. Additional
triangle contacts on existing 5 crossing strands (133 pair differences)
remain unapproved; no new contacted strands, no new independent head or
same-strand intersections, no face triangle reversal, tooth exterior probe
0, pose diagnostic collapse/nonfinite 0. Hair/hair contact, full motion and
Pixel 8a not approved. The eye region IoU does not constitute photorealism.
The formal 95% gate and 3/80 formally accepted workflow count are unchanged.

Evidence includes target, five-round history, selected profile, individual
receipts and audit summaries; actual review GLB and rendered comparisons
are stored in the user's Library (IDs in summary).
