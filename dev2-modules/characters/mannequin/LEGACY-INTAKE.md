# Legacy image-processing asset intake — read-only source inventory (2026-12-27)

The new mannequin pipeline reuses *copies*, not runtime references, of selected legacy assets after license and quality review. Do not merge legacy branches into DEV2.

## Verified branch/path candidates
- `p232-heroine-image-build`: `assets/ai-reference/swordsman/{nude-front,nude-side,nude-back,outfit-front,outfit-side,outfit-back,equipped-front,equipped-side,equipped-back}.png`, `assets/ai-reference/swordsman/source-manifest.json`. Nine reference images found by Git tree listing; image bytes, provenance and visual quality not yet reviewed.
- `p232-heroine-image-build`: `assets/characters/hair-fitted-v1/female_hair_01_lod0.glb` through `female_hair_10_lod2.glb` (tree-listed). Inspect geometry, license and attachment points before copying.
- `p587-image-to-face`: `.github/workflows/p458-hair-recognition.yml`, `p561-source-registration.yml`, `p287-image-blender.yml`, `p298-character-batch.yml`, `face-v118-reference-intake.yml`, `face-v119-portrait-geometry.yml`, `face-v120-neutral-master.yml`. Review scripts called by these workflows and port only independently useful portions.
- `dev2-characters`: `.github/workflows/p619-reference-split.yml`, `p620-hair-studio.yml`, `universal-reference-4k.yml`, `p608-hair-fit.yml`. Existing DEV2 branch is also a read-only source pending compatibility assessment.

## Intake procedure
1. Resolve exact source commit SHA and original file blob SHA. Verify source-manifest and licensing (including rights to reference pictures and generated models).
2. Read actual workflow/script contents, identify dependencies and copy implementation into `dev2-modules/characters/mannequin/` under new paths; never use a live dependency on legacy DEV branches.
3. Copy only approved reference images to an isolated staging directory, preserving hashes and provenance. Do not treat a Git tree listing as completed image copy.
4. Validate image dimensions, alpha, view orientation, source consistency and whether body/head are visible. Reject mismatched views.
5. Extract reusable masks, landmarks, UV projection methods and hair segmentation without prematurely generating final faces.
6. Keep all official approval and publication flags false. No formal registry changes, 2D placement or production publishing.

## Status
Source branch trees inspected; paths identified. Binary images/GLBs have **not** yet been copied, visually inspected or licensed. Face generation remains deferred.
