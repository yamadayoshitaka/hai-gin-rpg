# Stage asset batch v2
Run `python tools/stage-batch/inventory.py --inventory-only` from repository root. The inventory is derived from the live catalog and tile definitions; additional map/road entries are proposals, not confirmed existing assets. Symbolic bridge dimensions must be resolved from the current bridge clearance module before geometry production.
 
## Source contract
assets/stage-source/<id>/<slot>.png. Each view is an independent original, native minimum 512 pixels on both axes, working target 4096. Do not treat upsampling as native detail. Preserve originals. Building sources additionally require interior views, measured plans for every floor, sections, entrance and stair coordinates. The initial gate only checks PNG headers and dimensions, not artistic quality or complete per-floor coverage.
 
## Production gates (not yet implemented)
1. Decode and validate sources; remove backgrounds, derive silhouettes and calibrated dimensions. No missing-view substitution without review.
2. Blender: measured geometry, UV projection, shared base color, normal, roughness, metallic and AO maps; preserve silhouettes, openings, and walkable interiors.
3. Multi-cell placement: anchor, occupied cells, rotation, height, sockets, terrain seam matching. Keep existing dimensions; expand maps rather than shrink castle to fit. Separate occupancy from collision.
4. Animation: wind shader weights for foliage, flow for water, flame, door hinges; every physical asset has impact/damage/collapse clips or equivalent state transitions. Roads and terrain have actual crater geometry, bridges have broken spans. Water uses displaced/frozen state rather than rigid rubble.
5. Destruction: intact/damaged/broken variants, material-specific fragments, local collision and navigation updates, persistence; cap active debris and settle into static geometry. Never leave invisible collision.
6. LOD0/1/2, texture compression, instancing, room visibility, mobile frame-time and memory tests with 100 combatants.
7. Export GLB/BLEND, JPG comparisons, manifest, collision/nav data and audit. 95% silhouette overlap is a target, not proof of overall quality. Do not publish unverified assets.
 
## Status
Inventory and preliminary source gate only. No Blender reconstruction, runtime integration, or deployment yet. Manual workflow only; no paid services or schedule.
