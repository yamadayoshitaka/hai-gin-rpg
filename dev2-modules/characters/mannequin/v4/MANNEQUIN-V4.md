# DEV2 manneqin V4 — anatomical parametric candidate (2026-12-27)
Status: unapproved / no placement / no publication. V3 preserved. Independent DEV2 development branch only.

## Core contract
- Data-only MakeHuman CC0 source, exact 371 asset SHA256 + Git blob checksum in assets.lock.json, pinned 2 upstream commits. No proprietary images or game characters. The original female preset is an independent example.
- 13,380 body cage vertices, 13,378 quads; one closed connected component, no nonmanifold edges. Stable anatomical UV. 163-bone common skeleton; top four normalized weights. Continuous lips and eyelids in body; separate teeth, tongue, eyes, lashes, brows and hair.
- 179 real source controls / 339 directional morphs: nose 21, lips/mouth 22, eyes/eyelids L/R 34, ears L/R 22, head 17, cheeks 8, chin 7, forehead 4, brows 3, expressions 12, neck 8, torso 9, hips 7, abdomen 4, buttocks 1. Adult macro: sex blend, height, build, muscle and three source shape-blend weights. Mass is not calibrated to kilograms.
- Separate controls for bilateral eye radius/gaze, common iris/pupil size/color, lashes upper/lower x both sides density/length/curl/fan, brows both sides density/thickness/height/arch/length, teeth/tongue dimensions and ten named hair regions each length/volume/wave/sweep/density/width/tip. Accessories re-fit on regeneration; not all live morph linked. Dental helpers are generic, not individual tooth models. Joint correction morphs not yet implemented or validated, no motion retarget approval.
- LOD0 editor morphs, LOD1/2 baked preset (no live morph), decimation and hair thinning. Same skeleton. Current triangles approx 165610/68104/36476: exceeds mobile target; no Pixel 8a test, optimize hair/texture LOD before release.
- Base skin is generated from anatomical UV masks and procedural pore/roughness/normal, NOT photo skin. Iris from CC0 atlas. Optional rights-cleared pre-aligned UV atlas or front/side/back orthographic skin-only RGBA calibrated panels via project_reference_v4.py. Hidden texels retain base atlas; no automated landmark extraction, lighting removal or image matching. Synthetic projection smoke test 15,713/65,536 atlas texels.
- CI independently builds and validates three LOD; only unapproved artifacts. No registry, 2D maps, old environments, integration or publication mutation. No automatic visual approval. Image QA: first render opaque corneal proxy and rough hair; revised eye proxy omits opaque cornea and hair flow smoothed. Face anatomy substantially improved, but hair/eyebrows/skin fail photoreal bar. More detailed oral tissue and dynamic eyelid/eye/accessory contact still required. Review on actual GLB and apply maximum five quality revisions with history; no approval until all requirements pass.

## Local use
```sh
python3 fetch_assets.py --out assets
python3 make_textures.py --assets assets --preset preset_female.json --out textures
blender -b --python-exit-code 1 -P generate_v4.py -- --assets assets --preset preset_female.json --textures textures --out result --render --lod 0
blender -b --python-exit-code 1 -P qa_v4.py -- result/mannequin_v4_lod0.glb result/roundtrip.json
```
Pass --clay for material-neutral human without hair. Edit preset JSON, then regenerate to preserve correct anatomical relationship. For calibrated image projection, see script and manifest sample; pass projected atlas via --skin to make_textures.py. Preserve input authorization, no image-based reproduction of existing proprietary game characters.

## R2 experimental candidate (2026-12-28)
Use preset_generic_structure_r2.json with generate_v4.py or the explicit refit_existing_v4_r2.py path on the verified R1 .blend. Existing R1 presets/hair_flow.py retained. R2: actual-head multi-layer detachable clumps, 9 regions and fixed per-LOD topology, independent root/part/density-as-coverage/width/length/lift/flow controls, original packed UV fiber PBR, 25 bounded face micro geometry controls, 10 material finish controls. Existing 339 morphs remain; new clump/micro controls regenerate, not live morph-coupled. Local R1 refit passed LOD0 GLB roundtrip and skin audit, new parameter topology tests (one composite variation) and generated all three hair LODs. 292768 total triangles; actual five-view review still fails visual target. Full locked-source CI and mobile performance not run. See docs/design/MANNEQUIN-V4-STRUCTURE.md.
