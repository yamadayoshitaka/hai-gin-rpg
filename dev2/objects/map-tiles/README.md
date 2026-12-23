# DEV2 terrain tile pipeline (2026-12-23)
- Scope: dev2-objects only. No legacy DEV/STAGE/PROD writes.
- Input: ChatGPT-generated 4x4 terrain atlas image, grass through boulders.
- Batch: `python dev2-modules/objects/map-tiles/build_terrain_atlas.py input.png output/`.
- Outputs: 16 WebP textures and manifest.json with stable TERRAIN_001..016 IDs.
- Current status: preprocessing batch committed; source atlas is held in the conversation, NOT committed to GitHub; not connected to 3D viewer, registry or publish workflow yet.
- Required follow-up: ingest generated source PNG into repo or Actions artifact, execute batch, inspect actual seams, wire manifest into 2D/3D terrain material registry, add shared-edge vertex sampling, material blending, shoreline mesh, shader wind/water movement, test Pixel 8a FPS and screenshot, record commit/run/publication in docs/design/DETAIL-DESIGN.md.
- Critical: tile texture wrapping alone cannot fix square shoreline meshes; edge continuity and biome blending are separate tasks.
- Image processing should preserve already approved models and never regenerate GLBs.
