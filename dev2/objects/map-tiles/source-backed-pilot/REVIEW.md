# DEV2 198 — source-backed redesign, actual local visual review 2026-12-27 JST

## Actual result, not simulated
Blender 4.3.2 (CPU Cycles), 7 distinct backlog slots × 3 LOD = 21 GLBs on pass 1, plus 3 targeted candidates × 3 LOD = 9 GLBs on pass 2. Each reopened in a fresh scene; 4 PNGs per candidate/revision, 40 total. Independent qa_validate.py checked embedded images, dimensions, GLB/PNG SHA-256, triangle limits, and image decode. 30 validated GLBs; 21 current LOD slots, not 30 distinct slots or 198 finished.
NO formal approval, registry changes, 2D placement, 3D integration/publication or Pixel 8a live measurements. A visual PASS is not formal game approval.

| Slot | R1 visual result | R2 visual result | Next condition |
|---|---|---|---|
| BOULDER | Appearance PASS: irregular realistic rock shape, mineral variations, roughness; LOD silhouette largely maintained | Not needed | Device/game renderer, actual collision/scale, registry/individual viewer |
| LEAF_LITTER | HOLD: authentic base/normal but flat ground, no close walk-height seam proof | Not run | Close-up & adjacent tile repeat/seams, leaf height/density |
| FERN | REJECT: leaf silhouette narrow source coverage; alpha-cutout source violates near vegetation preference if treated as solid; identical triangle count at all LOD | Not run | Real multi-blade geometry/leaf thickness and appropriate LOD |
| SCATTERED_PEBBLES | HOLD: real stone geometry, near looks sparse and scaled inconsistently; edge/seam and close-angle need testing | Not run | Size/coverage calibration, continuous game field |
| PATH_FOOT | REJECT: black atlas backing/oversized leaf clumps, weak path | REJECT: actual curved blade geometry removes black backing, too sparse and weak road separation | Actual vegetation/grass-ground PBR; denser coherent edges, path distinction |
| FOREST_GRASS | REJECT: white sand not grass, black clumps, abrupt limits | REJECT: no black backing; white substrate, insufficient green coverage and LOD density | Real grass-ground PBR, blend and greater coverage; do not fake sand as grass |
| RIVERBANK | REJECT: repeating ripples and synthetic-looking surface | REJECT: patterned ripples removed; blue-grey surface and noisy highlights, still no convincing shallow/deep water or runtime reflection | Physical river bed/wet bank, lighting/water shader and game renderer |
 
Source: historical GitHub Actions artifact originals, per-file SHA-256 verified. Poly Haven geometry & textures license reference held in manifest. AmbientCG photo PBR base and normal verified byte-for-byte from older derivative GLB; roughness is the packed green-channel derivative; capture method is archived metadata, not independent scientific verification. Tree source recovered; previous tree optimized LODs visibly lose canopy and far silhouette, therefore no tree approval. Source pack depends on retained artifacts: if missing, the relevant lane stops before generation; a durable source mirror/reacquisition must exist before scaling.
R1 and R2 are separately retained, with new V3_SOURCE_REDESIGN IDs for truly separate source-backed implementation, mapped to former V2 slots; old V1/V2 histories are untouched. Technical aborts before complete renders are not visual revisions. Local folder ID was rekeyed after rendering; GLB/PNG bytes unchanged.
Before 198 scale-out: successful representative tree/terrain + rock, visual and device/render acceptance. 59 other backlog slots stay ungenerated in this source-backed design. Manual render review each revision, maximum five; no automatic subjective visual judgment or auto approval. The repurposed single existing workflow independently reproduces the checked representative designs, not blind all-198 build.
