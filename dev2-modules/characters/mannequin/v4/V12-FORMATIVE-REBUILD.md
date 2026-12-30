# V12 local formative and contact rebuild (DEV2-only)
2026-12-30. Original V10 editable and fixed review GLBs, V11 outputs and histories remain immutable. No old environment modification. Not quality-approved.

## Formative controls
- 58 independent shape axes for lid inner/mid/outer arcs, eye ends, iris / pupil, lip shape / corners. Source V10 and V11: 232 each, 464/464 individual signed endpoint/midpoint probes; 4 mixed signed profiles. Eyelash 228 roots bound to actual mesh triangles by barycentric coordinates and original offset. Iris/pupil boundary separation checked. Not global collision coverage.
- 23 independent jaw / chin / cheek and nasal controls; 92/92 signed probes; two mixed profiles. Nose depth unobservable from frontal image. Existing topology retained.
- 14 frontal fringe/temple shaping and repair axes; physical hair roots first three rings locked. Actual skin-distance envelope 0.6 mm; inward sweep and some mixed profiles rejected.
- 19 independent local existing PBR color / contrast controls. One eight-axis generic texture test, no source pixels. UV and geometry preserved. Actual RGB fitting not implemented.
- 95 new shape + 19 appearance controls; preserve the prior stack. The V12 shape overlay registers 150 V11+V12 shape axes; compatibility of all legacy parameter IDs and all projected derivative paths is not yet proven.

## Run and verification
Use existing V4 numeric Python environment, Blender, native V11 raster. From v4/numeric use portrait_profile_v12.py <source.glb> <JSON profile> <fresh target.glb> <receipt.json>. V10 fixed review source SHA e17a89b4a8b075e854ef2fa6031eecd8ec0ce9829c945e08804eb35433bac457. Two non-reference profiles in evidence/v12_narrow_profile.json and v12_wide_profile.json are independently formed and reloaded. Evidence/v12_generic_projection_response.json records independent projected eye-mask changes. Texture probe in evidence/v12_material_probe.json.

Safety-only target starts from the V11 fixed review SHA 4b0cd318fb98bf80f2bebad809b36ddbc8bdfc42e1a298f23e993fd5ea3859c8. Input profile {"hair12:R.fringe.clearance_repair":1.0,"hair12:R.temple.clearance_repair":1.0}. Output SHA 4b86348634f3933122e9a1b23f53cbfbc8b23fca6b3fba42e24a31b88b02c755. Reloaded triangles tested with Blender BVH: R fringe 206->0 pairs; R temple 62->0 pairs, no new distal contacts, no new same-strand/head self pairs. Existing crown 588 / side L 1650 / side R 1602 contacts remain; inter-strand/body/animation collisions not certified. Oral probe 0 protrusions / holes. Three synthetic rig poses (163 bones) show zero nonfinite coordinates and new collapsed triangles. Actual frontal, 45, side, back, hair-hidden renders.
- Library GLB libfile_d995397b55548191a7eb1f03bd349e45
- Library multiview libfile_9e6980881f7c81918f0f540cb54c1fdf
- Library generic profile comparison libfile_8db87b1e39788191bf5b2a1fbaad27ef

Read-only prefit same five-region IoU 70.0%, six with jaw 69.1%, both eye apertures 81.0/82.7%, iris 89.4/87.8%, pupil 70.9/75.1%, lips 93.0%, visible brow 59.6%, exposed forehead 33.8%, jaw polygon 64.6%, jaw band 9.6%, nose hand-landmarked point distance proxy 97.9%. Not visual similarity, true hairline/root or nose 3D geometry. No original regression consumed during these formative tests.

## Separate original-image regression
User granted a NEW separate max-five-round frame on 2026-12-30 after completion of formative safety tests. Preserve old 7/10 and V11 5/5 histories. Run portrait_fit_v12.py <V12 safety.glb> <V10 fixed review.glb> <v11_target.json> <fresh output dir> --authorization owner-approved-separate-frame --rounds 5. Gate rejected absent approval before opening paths. 86 selected frontal axes over five passes; per pass up to 67 derivative probes and five proposals; not all 150 axes, nor legacy whole-body axes. No RGB material regression; not a complete projection path certification. The authorized run is in progress; update separately with measured outputs and all outcomes. No Actions/integration/publish. Formal roadmap remains 3/80.
