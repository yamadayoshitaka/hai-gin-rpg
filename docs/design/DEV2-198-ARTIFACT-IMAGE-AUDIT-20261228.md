# DEV2 198 — 7 Artifact actual-byte/image audit (2026-12-28)

Run 52125985595: all 7 ZIP artifacts downloaded and opened. Verified 21 near/mid/far GLB binary headers, byte lengths and per-manifest SHA256: 21/21 PASS. Reviewed 28 actual PNG renders (four each) in a seven-row contact sheet. This is not a new generation, and is not formal photoreal approval.

| Candidate | Revision | near/mid/far triangles | Visual finding |
|---|---|---|---|
| BOULDER | 1 | 11990/3990/1490 | appearance promising; game scale/collision/device unverified |
| LEAF_LITTER | 1 | 4608/1152/288 | HOLD: flat surface, walk-height relief and seams unproven |
| FERN | 1 | 784/784/784 | REJECT: LOD does not reduce triangles; leaf geometry needs redesign |
| SCATTERED_PEBBLES | 1 | 10768/3864/1422 | HOLD: sparse/scale inconsistency, seams unproven |
| PATH_FOOT | 2 | 8508/2602/958 | REJECT: insufficient path separation and edge density |
| FOREST_GRASS | 2 | 8508/2602/958 | REJECT: white substrate, grass sparse |
| RIVERBANK | 2 | 9456/3624/1456 | REJECT: water depth/reflection implausible |

Manifest source records inspected: Poly Haven and ambientCG attribution/license URLs present; independent upstream bytes/license validation still outstanding. Original 40 PNG includes historical revisions; only 28 PNG from current 7 artifacts reviewed now. Formal approvals 0, registry 0, 2D saved 0, published 0, Pixel 8a measurements 0. Remaining 59 distinct candidate slots not produced in source-backed redesign. Do not increment revision counters for this inspection. No new GLB build/CI run triggered. Preserve old branches, candidate histories, and approval gates.
