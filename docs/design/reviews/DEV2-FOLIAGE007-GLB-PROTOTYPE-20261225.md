# DEV2 Foliage007 GLB prototype — binary artifact inspection (2026-12-25)

## Reproducible CI evidence
- Commit: ba891acd30b6e862332631160958756f277feaed
- Workflow run: 51690092220, completed successfully.
- Artifact: 17810417318, SHA256 digest: 6b0aefea70754b4dc70351a16cf8f0220930570a1c15af44a6143fab297427ee, 2,979,271 bytes.
- Downloaded ZIP and enumerated all seven entries. Verified the generated candidate JSON and three GLB files are present.
- near.glb: 821,328 bytes, 320 triangles, SHA256 0a0097f6c43016f964aa8c3b92298a59e1ec510b889c54d65bd4700e0a11757b.
- mid.glb: 808,724 bytes, 140 triangles, SHA256 4f0829fbc4f27b8bb41b128d2e49b88fa238434fba7c9adf5cb3ecd4c3666097.
- far.glb: 801,720 bytes, 40 triangles, SHA256 41bc36acc7ee045b805ae0b09391ff1cdd63e95db3fa816289f957385bff0c12.
- Original source: ambientCG Foliage007, CC0-1.0, source archive SHA256 b7c158685cc9b3256f565e054fda8655289ed7266d6319b93ab38f6311453323.
- Atlas includes SHA256-tracked color.png and alpha.png and four prototype UV regions.

## Strict quality gate
- Source provenance: PASS.
- Blender GLB export and three LOD file existence: PASS.
- Candidate status: UNAPPROVED_ATLAS_PROTOTYPE; approved=false, visualApproved=false, registryMutation=false, cyclesRendered=false.
- The four UV regions are only coarse vertical bands, **not yet validated as independent non-clipped silhouettes**. In particular the third region spans only U 0.5..0.537 and the fourth U 0.756..0.861; inspect for truncated foliage and repeated strips.
- **Cycles near/mid/far rendered-image review, actual GLB viewer, seam inspection, alpha silhouette, mobile GPU/LOD regression, master registration, 2D->3D pipeline, and deployment remain NOT VERIFIED.**
- No formal approval or 2D placement. Do not relax photoreal standards or revive cycle-5 failures.

## Next work
1. Generate Cycles close/mid/far review PNGs from these exact GLBs (prefer loading exported GLBs to catch exporter/material issues), with alpha cutout enabled and controlled lighting.
2. Review actual pixels for hard card boundaries, thin/truncated blades, repeated shapes, density and silhouette, compare to photoreal reference.
3. Refine UV isolation/cluster placement if deficient; rerun full regression and record evidence.
