# Foliage007 alpha-cutout Cycles review — FAIL (2026-12-25)

- Commit: 0411b196e3ba3e22daf694cc834604eccb17bc07.
- Run: 51701050349, success. Artifact: 17813929239 (11,349,705 bytes); inspected 3 GLBs and 9 Cycles PNGs.
- Real rendered-image verdict: **FAIL**. Near and mid LOD have opaque-looking black masses behind grass blades; far LOD is sparse. Thresholding the alpha at 0.38 did not resolve this.
- Original photographed atlas color/opacity inspected: nine isolated grass sprigs on a pale backdrop. Approximately 2.29% of alpha pixels exceed 100. Opaque source pixels have average RGB approximately (120,139,76) and none have mean RGB under 50. Thus black blobs in rendered result are **not black source vegetation pixels**.
- Primary hypothesis: accumulated self-shadowing and/or glTF-exported alpha/lighting interaction from overlapping cards. Investigate by rendering imported GLBs with neutral flat lighting and by checking exported glTF alphaMode, texture alpha wiring and shadows. Do not mask the failure with further arbitrary density changes.
- Original atlas contains individual sparse sprigs, not a photographed dense grass clump; even fixing shadows may not yield a convincing dense grass field. Consider alternative source with full grass clumps while preserving CC0 provenance.
- Keep asset **UNAPPROVED**. No registry mutation, 2D placement, integration or public release. This is not a quality pass. Every regeneration requires regression evidence.
