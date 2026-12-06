# Common character hair input P386

Keep the original 34-cell character sheet and all existing face/action cells. Additional dedicated hair references are optional for diagnostic runs but required for quality approval.

For each character directory, add hair_only/manifest.json and RGBA PNGs. Every PNG has the exact dimensions, framing, scale, pose and view as its corresponding native hair crop in the original sheet. Transparent pixels are non-hair. Do not shift or crop the hair in isolation. Preserve hair covering the forehead or ear, side locks, tips, rear tie and visible hairline. The original sheet is still mandatory. No character name controls the hairstyle.

Manifest example:
```json
{"version":1,"coordinate_space":"native_hair_crop","views":{"front":{"image":"front.png","parts":{"sideburn":"front_sideburn.png"}},"left45":{"image":"left45.png"},"left90":{"image":"left90.png","parts":{"sideburn":"left90_sideburn.png"}},"back":{"image":"back.png"},"right90":{"image":"right90.png"}}}
```
Part masks are grayscale 0/255, same pixel coordinates: fringe, sideburn, loose, braid, bun, ribbon, tail. Only include observed parts. At least front or back plus one lateral mask are required for a 3D part candidate. Split left and right components visibly where possible. Put ribbons in the ribbon mask; RGB hair should exclude non-hair accessories. Explicit masks are reference evidence, not proof of hidden depth. Require distinct genuine angles; legacy right45 is excluded until source angle is corrected.

Legacy input without hair-only assets yields automatically estimated hair-only PNGs under work/p386/hair_only; those are review-only and never explicit reference evidence. Hairline is sampled at 128 azimuths on the fitted bald head; missing observations are marked inferred. Broad independent scalp locks are fitted to reference masks. No one-piece shell. Review source/actual overlays, hairline JSON, part dimensions, sway and complete JPG before promotion. Current prototype does not certify semantic separation, hidden depth, collision or identity, and never deploys an unapproved model.

Use the same template for any character. Scheduled runs remain disabled.
