# REG-02 inventory and integration plan
Status: inventory partial; integration and tests pending.

## Verified source contracts
- `tools/universal-model-studio-v1/measure.py`: combine(data,height_m=None), four orthographic silhouette width_px/height_px pairs; normalized dimensions, optional metric dimensions, opposite-view disagreement. No absolute scale inference.
- `tools/universal-model-studio-v1/part_measure.py`: fuse_part(part_id,boxes,frames,height_m), semantic pixel boxes and silhouette frames in aligned views; candidate metric centers/dimensions, missing axes null, disagreement. No automatic segmentation. anchor_offset provides translation only.
- `dev2-modules/objects/generate.py`: reads fixed CHAIR_001 design and materials.json; part size/positions/rotation/machining; cube, lathe, bend, carve and bevel; outputs candidate.glb and prototype physics.json. Generalize inputs and isolated output directory before integration; preserve existing candidates and approved revisions. Single material and flat parts currently; nested ASSY and per-part material support pending.
- `.github/workflows/dev2-object-generate.yml`: Blender installation, generation, GLB header and mass checks, candidate commit, central publication dispatch. Integrated registration must separate generation from publication.
- `.github/workflows/p287-image-blender.yml`: face-specific reference scene, not object mesh generation. Reuse only applicable intake patterns; no paid API calls.
- `scripts/product_recovery_blender.py`: rig motion baking, not object reconstruction; exclude from REG-02.

## Next
Inspect existing universal studio image intake/segmentation and tests; define composite crop regions, per-view silhouette frames and semantic boxes with source image hash, projection, observed/estimated provenance and confidence. Unknown scale or missing axes must remain unknown; no fabricated measurements. Reuse existing measurement functions with candidate-only outputs. Then normalize PART/ASSY/material inputs and parameterize Blender. No publication or approval in REG-02.
