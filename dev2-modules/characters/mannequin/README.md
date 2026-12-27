# DEV2 image-to-character mannequin — isolated prototype contract (2026-12-27)

## Purpose
Build reusable anatomically plausible full-body humanoid base meshes that can be fitted to a character reference image without confusing texture transfer with geometry reconstruction. This is an independent development lane, not a replacement for terrain/vegetation/water/road jobs.

## Assets and deformation
- Neutral A-pose, standardized meters, consistent forward/up axis and UV seams.
- Head topology with closed eyelids, eyeballs, lips, ears and nose; no texture-only geometry claims.
- Facial shape keys: jawOpen, blinkLeft, blinkRight, smileLeft, smileRight, browRaiseLeft, browRaiseRight, eyeWideLeft, eyeWideRight, mouthFunnel, cheekPuff, noseWidth, chinLength. Preserve neutral basis.
- Body shape parameters: height, shoulderWidth, torsoLength, armLength, legLength, hipWidth, bodyBuild. Validate extreme settings against self-intersection.
- Humanoid armature: pelvis, spine, chest, neck, head, clavicles, upper/lower arms, hands, thighs, shins, feet; fingers optional prototype stage. Bind and weight-paint before motion QA.
- Separate replaceable hair, clothing, eyes and accessories; do not bake them into the body.
- PBR base color/normal/roughness; UV-safe face atlas with neutral expression as default. Expression must remain valid without textures.
- Image matching is an explicit staged operation: image landmarks -> parameter fit -> human review -> UV projection -> hair/outfit generation -> rig validation. A single frontal image does not establish unseen back/side geometry.

## Generation and QA
1. Prototype female and male neutral bodies with matching skeleton conventions. Keep generated candidates in isolated dev2-only candidate paths, never official registry.
2. Export GLB with skin/joints/weights, facial morph targets, and 3 distinct near/mid/far LODs. Never claim a Blender mesh or screenshot is a validated GLB.
3. Validate GLB structure, glTF schema, UV/PBR, bone weights, morphology extremes, silhouette preservation and clipping. Check neutral pose and basic animation.
4. Render head closeups and full-body front/side/back/three-quarter at each LOD. Review actual images manually on each revision (max 5 per candidate ID).
5. Record triangle counts, texture sizes, peak RAM, draw calls, FPS and load time on Pixel 8a when actually measured. CI estimates are not device measurements.
6. Mark approved=false, registrationReady=false, placementAllowed=false and publicationAllowed=false until visual, structure, license and device gates pass.

## Integration boundaries
- dev2-objects -> dev2 -> hai-gin-rpg-dev2 only after formal approval.
- Existing DEV/STAGE/PROD/MAIN/OW, V1 originals, candidate history, approved registry and canonical 2D map must remain unchanged.
- Commercially usable free OSS only; retain asset/license provenance.
- Parallelism: mannequin generator/rig/face fitting QA run independently of seven map-tile category jobs. Avoid concurrent writes to the same design file; append integration notes after verifying HEAD.
- Success definition: reusable GLB whose facial morphs and rig work, whose reference-image match has been visually judged, and whose Pixel 8a budget is measured; not just CI success.

## Status
Design specification committed; generator, actual GLB, rendered images, manual approval and device measurements are not yet verified.
