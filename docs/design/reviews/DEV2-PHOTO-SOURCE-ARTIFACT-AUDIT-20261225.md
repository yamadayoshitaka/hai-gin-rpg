# DEV2 photo source evidence audit — 2026-12-25

Source: GitHub Actions run 51668243013, artifact 17801598799 (`dev2-photo-source-evidence`), branch `dev2-objects`, run head `42e1c953d4c409d5909eae129d6db816025ff42a`.

## Verified from downloaded ZIP

The ZIP contains **only** `Foliage005.json`, `Foliage007.json`, and `Foliage008.json`; it contains **no image pixels**. All three JSON reports record a Color JPG, an Opacity JPG, NormalGL JPG, Roughness JPG, and source-archive and per-map SHA256 values.

| Source | Color / Opacity dimensions | Source archive SHA256 | Opacity map SHA256 |
| --- | --- | --- | --- |
| Foliage005 | 1024×512 | `11cfa6b7420b91a7fc9d68e4f0eea9d8dce102b3e1364b38d94df8dbffb24839` | `678a80953ebf7105f49f10f317c7f2da537aeec59c58d1e5c1591ed269aee4e2` |
| Foliage007 | 1024×1024 | `b7c158685cc9b3256f565e054fda8655289ed7266d6319b93ab38f6311453323` | `919277d9870119a82203eff3c1c41087f6595dd50e9c76985ff015412c30a975` |
| Foliage008 | 1024×1024 | `3feeee164be2ed6a410a76b52130c0e5a36450fb9d3a66ccd77ce4d29a49c5ad` | `492f49c028e4bc415525e77cf7918f76d53ceb84712a3bb91818597b68df946e` |

Source URL pattern: `https://ambientcg.com/get?file=Foliage00X_1K-JPG.zip`; license recorded by inspector: CC0-1.0, `https://ambientcg.com/license`.

## Quality gate / unresolved

- `opacityMapPresent=true` proves the named map exists, **not** that it provides a usable isolated leaf, grass or flower silhouette. All reports explicitly have `standaloneSilhouetteVerified=false`, `atlasManifestValidated=false`, `approved=false`.
- The current inspection workflow uploads JSON metadata but does not upload the inspected image pixels. Next step: produce *bounded-size* visual evidence of Color, Opacity and color-with-alpha composite and measure foreground coverage / connected components; preserve source SHA and licensing metadata. Manually inspect before choosing UV regions.
- No new atlas manifest, GLB, Cycles comparison, individual viewer rendering, Android performance measurement, 2D placement, integration or publication is established by this audit.
- Preserve the three prior revision candidates at `photorealRevisionCycle=5`, `active=false`; do not overwrite evidence, rename IDs to bypass the cap, or generate an unauthorized sixth iteration.
- Continue only through object master → individual GLB visual verification → photoreal gate → saved 2D master → 3D field; do not revive manual approval buttons.
