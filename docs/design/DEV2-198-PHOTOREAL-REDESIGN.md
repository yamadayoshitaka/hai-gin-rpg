# DEV2 198 GLB — photoreal-first redesign (2026-12-27)

## Decision
Stop treating "198 exported files" as success. The previous procedural generator uses simple primitives and synthetic textures; neither constitutes evidence of photographic realism. **No automatic approval, registry write, 2D placement, or publication.** Keep old DEV/STAGE/PROD/MAIN/OW untouched.

## Architecture
1. **Source acquisition**: each of 66 candidate IDs must have a traceable, commercially usable CC0/compatible source mesh or high-resolution photo/PBR set; record source URL, author, license, downloaded hashes, and applicable use rights. For vegetation, require coherent stem/branch/leaf topology. For water/terrain, allow physically meaningful authored meshes and PBR sets. A synthetic noise image is not a photoreal source.
2. **Candidate-specific geometry**: terrain/relief/vegetation/water/road/transition/detail have distinct semantic mesh builders; prohibit generic sphere/cube/heightfield as the sole representation for named features (e.g. cave entrance, bridge, riverbank, tree).
3. **Export**: preserve baseColor, normal, roughness and optional ORM using UVs and packed GLB textures. Bake Blender-only procedural shaders to actual images. Keep high-quality master separate from optimized near/mid/far LOD. Shared materials, instancing, compression and mobile triangle/texture budgets.
4. **Evidence**: reopen each exported GLB in a clean Blender scene; render near/mid/far from comparable camera and lighting, not just original .blend. Capture triangle count, texture dimensions, byte size, silhouette and material screenshots.
5. **Review**: visually inspect *all three LOD renders* and compare with source/reference; reject flat materials, toy-like silhouettes, fake geometry, seams and severe LOD popping. Vision model may suggest repair actions but cannot approve. A human/ChatGPT must inspect each revision, maximum five; maintain complete immutable revision history.
6. **Release**: only individually approved candidates enter object registry → 2D map saved as source of truth → integrated/published 3D. Failed candidates stay quarantined.
7. **Parallelism**: seven independent category lanes; within each lane per-candidate work queues and cache reuse. One candidate's failure must not block other independent candidates. Skip verified successful assets by content hash. Fail closed if missing real source, unavailable VLM, or failed GLB reopen.

## Two parallel deliverables
A. **198 GLB quality track**: 66 × near/mid/far. Report generated, inspected, approved and rejected counts independently. Never report "198 done" on export alone.
B. **Walkable photoreal field**: build a minimal terrain/rock/vegetation/road area from approved assets, separately fix 2D save→3D reflection, character movement/camera and Pixel 8a performance. Do not wait for all 198. No unapproved placeholders in the formal published field.

## Acceptance demonstration before scale-up
Select one rock, one tree and one terrain candidate. Produce source manifest + real GLB + reopened GLB render + three LODs + human visual decision + mobile audit. **Only after this succeeds** scale the identical workflow to 66 candidates. This is a feasibility gate, not a reduction of the final scope.

## Current status
This is the redesigned specification, **not** evidence of successful generation. Existing V2 workflow must remain manual-only. The existing procedural GLBs and synthetic PBR textures are prototypes, not accepted photoreal assets. Do not trigger the 198 GLB batch until a real-source path and visual inspection have been demonstrated.
