# Foliage007 shadow A/B and GLB material inspection — FAIL

- Commit 61a42956a873ba67de095cc57afed82c4de76efb; Actions run 51702424172 succeeded.
- Artifact 17815014679, 19,459,203 bytes. Inspected all 18 Cycles PNGs and three GLBs.
- Compared close shots for near/mid/far LOD, with original and no-card-shadows. **Black opaque-looking masses remain virtually unchanged when card shadows are disabled**. Therefore shadow casting alone does not explain the defect.
- Parsed near.glb binary JSON and embedded PNG: glTF material alphaMode=MASK, alphaCutoff=0.38, doubleSided=true; baseColorTexture index 0; embedded image is 1024x1024 RGBA with alpha extrema 0..255. Thus alpha texture is present in the exported GLB; do not claim alpha is missing.
- Remaining hypotheses: stacked dark backface PBR shading, overlapping opaque alpha cutouts and alpha threshold, atlas region including unintended pixels, geometry intersections, and import/render transparency implementation. A/B unlit/emission render and geometry inspection are required to isolate them.
- **Visual verdict: FAIL.** No approval, common registry mutation, 2D placement, integration or publication. Preserve prior failed evidence and full regression gate.
