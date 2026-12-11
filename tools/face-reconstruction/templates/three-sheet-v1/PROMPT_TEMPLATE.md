# Three-sheet character reference contract

Use the same approved character identity for all three sheets. Replace only character appearance, hairstyle and applicable accessories, not the semantic slot names or layout. Do not copy another character's geometry. No clipping, no labels overlapping the image crops, neutral consistent camera/lighting, fixed scale across corresponding views, no background shadows. Preserve left/right orientation.

- bald.png: match the fixed reference-sheet positions in manifest.json; eight bald views, open/closed eyes, nose front/side, lips closed/open, each ear. Skinhead includes neck, no hair. Generate the same individual, not a generic replacement.
- hair.png: 5x4 cells in manifest order. Hair only, empty head cavity, independent visible hair locks, roots, nape, braid, bun, ribbon and clasp. For absent styles mark the corresponding slot not applicable in registration; do not invent accessories.
- assy.png: 6x4 cells in manifest order. Assembled views, exploded face/hair, attachment closeups, oral cavity/teeth, eye/lid assembly, expressions, five visemes and blink. No invisible geometry assumed verified.

The canonical layout reference is the actual registered Lucia P503 60-cell package, reassembled by p498_generation_requests.py. Use it for layout only; identity comes from the target original. Native short edge 512 is diagnostic, not a rejection gate. Apply free verified FSRCNN x4 and 4096-long-edge working output, then inspect contours, color and semantic content. Regenerate failed cells only. Upsampling does not recover observed native detail. Save each accepted native crop or replacement by slot ID and hash. Never replace already accepted slots implicitly.
