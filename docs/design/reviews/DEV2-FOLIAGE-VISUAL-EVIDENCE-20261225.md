# DEV2 foliage photo source: actual visual evidence review (2026-12-25)

## Verified evidence
- GitHub Actions run: 51668953081 (success), head ad32de43179cc52735c89290f55b9c96648c1343.
- Downloaded artifact: 17802047878, digest sha256:599c187e3365108de0005eb27e929974001225b3706d3a165e23ae883fc70e52, 1,090,049 bytes.
- ZIP contains Foliage005, Foliage007, Foliage008 JSON plus Color, Opacity and Composite preview PNGs (12 entries).
- Reviewed the actual composite PNG pixels (not merely filenames or metadata).
- All are CC0-1.0 ambientCG candidates; original source SHA256 and individual map SHA256 are in the JSON evidence.

| Asset | Transparent pixels (<32) | Opaque pixels (>223) | Visual assessment | Decision |
| --- | ---: | ---: | --- | --- |
| Foliage005 | 89.41% | 9.72% | Three broad horizontal blade segments, no intact rooted grass clump | Not suitable as a stand-alone clump; optional blade-detail source |
| Foliage007 | 97.21% | 1.47% | Nine sparse distinct grass clumps, recognizable roots and varying leaf directions | **Preferred prototype input**, not photoreal-approved |
| Foliage008 | 86.81% | 12.10% | Seven isolated long horizontal leaves, no full clump | Optional blade-detail source only |

## Gate decisions
- Source ZIP inspection: PASS (actual previews and alpha data verified).
- Standalone source silhouette: Foliage007 plausible for prototype; actual 3D silhouette still UNVERIFIED.
- Photoreal GLB, Cycles close/mid/far review, LOD/mobile performance: NOT VERIFIED.
- Atlas manifest SHA256, object registry candidate registration, individual GLB viewer: NOT VERIFIED.
- Formal quality approval, 2D master placement, 3D transition and public deployment: **BLOCKED**.
- Do not modify existing three cycle-5 failed assets, bypass approval gates, or change old environments.

## Next executable work
Use Foliage007 atlas with its verified source hashes, derive non-overlapping clump UV islands, build near/mid/far alpha-cutout PBR GLBs, capture Cycles renders from multiple distances, and verify the actual geometry/texture quality and mobile performance. Only then consider inactive registry candidate registration and quality review. Foliage005/008 can be optional supplementary leaf components; do not confuse source suitability with GLB approval.
