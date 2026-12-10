# Hair image generation / registration (P518)

1. Register the character's original as `assets/face-jobs/<character>/source.webp`.
2. Run `python tools/face-reconstruction/p518_hair_intake.py request --character <character> --out work/request`. Attach the actual identity.webp and prompt.txt to ChatGPT Images. Image creation is performed in ChatGPT, not an undocumented external API.
3. Save the unchanged generated sheet as PNG. Inspect the camera directions and absence of clipping/holes; record the actual cell mapping, SHA256 and any missing directions in layout.json. The two profile openings must face opposite directions. Generate missing views again, not by mirroring.
4. Store the PNG bytes as base64 chunks `assets/face-jobs/<character>/three-sheet-v1/hair-source-v2/part-00.b64` etc and layout.json, or use `register --sheet FILE.png --layout layout.json` for local testing. The registration script validates the identity and source checksums, splits PNG cells and removes green background without painting missing hair. Exact PNG remains unchanged. 
5. Run `python tools/face-reconstruction/p518_hair_intake.py register --character <character> --out work/intake`. Default strict input gate requires all ten views, >=512 native pixels on each cell edge and no foreground touching the cell edge. `--review-only` is explicitly diagnostic; it never approves the source.
6. Dispatch P518 with character ID, approved head run ID, artifact name and GLB basename. Head must use the existing normalized face coordinate system. The old head and face inputs are untouched. 4K interpolation is a working grid, not native resolution.
7. Inspect the registration review and hair comparison before segmentation or physics. Incomplete or review-only inputs cannot pass geometry quality.

Lucia's current candidate has nine mapped directions; right profile is missing because two cells face left. This is an explicit diagnostic run, not a full ten-view acceptance.
