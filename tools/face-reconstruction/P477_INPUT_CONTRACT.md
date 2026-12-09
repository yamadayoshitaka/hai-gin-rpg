# P477 hair reference intake (all characters)
- User-approved new Lucia reference: the silver braided hairstyle turnaround generated 2026-12-09. It supersedes the previous green sheet as the design reference, not as a complete reconstruction input.
- Mandatory 10 views: front, left 45°, left profile, left rear 45°, back, right rear 45°, right profile, right 45°, top, bottom.
- Every view: full head with hair, matching bald head, hair-only including accessory reference. Same character, hairstyle, scale and camera per corresponding set. Use a one-sheet crop manifest or individually supplied files.
- One-sided diagonals are not sufficient; no mirroring, copy, or interpolated invented missing views. Require at least 512 native pixels on the shorter side per cell; 4096 native pixels is the target, not an upscaled claim. Human review of actual view identity and resolution provenance remains required.
- Current six-view design reference provides front, left 45°, left, back, right, top. Missing right 45°, both rear 45°, bottom, and matched bald/hair-only views. Do not run legacy six-column parser on this board.
- P477 preflight is a hard failure if manifest/cells are missing, duplicate, or below minimum. No fallback to prior source.
- After intake passes, diagonal registration/calibration and fusion must actually be integrated and tested before Blender release. This preflight alone does not implement diagonal reconstruction.
- Same rules apply to other characters, not Lucia-specific coordinates. No scheduled jobs.
