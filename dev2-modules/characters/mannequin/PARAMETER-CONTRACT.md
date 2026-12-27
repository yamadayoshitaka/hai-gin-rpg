# Image-driven modular humanoid mannequin — parameter contract v2

## Separate geometry, appearance and rig
Use two neutral base bodies (male/female) with one shared humanoid rig naming/retargeting convention. Preserve independent body shape sliders (height, shoulder, chest, waist, hip, limbs) and skin materials. A texture must never substitute for an actual eye/nose/lip silhouette.

## Head parameter groups
- Eye: scale X/Y, separation, cant, iris radius/color, pupil size, eyeball depth.
- Eyelid: upper/lower curve and thickness, crease, blink, outer corner.
- Brow: height, width, thickness, arch, angle and color.
- Nose: bridge height/width, tip projection, alar width, nostril width.
- Mouth: width, lip thickness, commissure angle, open, smile, phoneme shapes.
- Face: head height/width/depth, jaw, chin, cheekbone, forehead, ear scale/rotation.
- Skin/eye/lip materials: albedo, roughness, normal, subsurface approximation, iris and sclera; preserve per-part UV.

## Hair slots
scalp, crown, fringe, left/right face-framing locks (side tendrils), left/right temples, left/right side hair, back, nape, gathered root, ponytail/bun/braid, flyaways.
Hair profiles: bald, buzz cut, short, medium, long, tied back, ponytail, bun, braid. No hair geometry for bald; scalp texture for buzz; short geometry for short cuts; geometry and alpha cards for longer styles. Bone chains for moving long locks; no unlicensed hair assets.

## Image-to-character fitting
Input photo(s) -> detect face/body landmarks, silhouette, hair segmentation, visible palette -> estimate normalized geometric parameters with confidence and explicit unknowns -> fit morphs and hair slots -> project/generate UV/PBR textures -> front/side/back render -> manual visual QA. One photo cannot recover hidden geometry or accurate 3D depth; default missing values and allow correction. Avoid unlicensed model weights and third-party asset restrictions.

## QA and integration
Unit-test parameter bounds, symmetric/asymmetric face controls, eyelid closure, mouth interior, UV continuity, hair scalp attachment, clip/intersection, bone weights, GLB morph export, rig retarget, 3 LODs, animation, texture size/VRAM and draw calls. Record actual Pixel 8a performance separately from estimates.
Keep approval flags false until manually reviewed actual renders; max five revisions per candidate ID; no map registry/2D/3D publish before approval.
This is a design specification, not proof that a generator or GLB has been built.
