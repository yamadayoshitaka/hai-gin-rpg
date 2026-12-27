# DEV2 anatomical quad mannequin V2 — design contract (2026-12-27)

Status: DESIGN / NOT APPROVED / NOT PLACEABLE. This document does not assert completed Blender geometry or visual QA.

## Decision
Do not use disconnected ellipsoids, voxel remesh or Blender Skin modifier as final topology. Retain old prototypes for audit only. Canonical body is an explicitly indexed, deterministic, single connected quad-dominant subdivision control cage. Mesh connectivity is not sufficient for anatomical quality.

## Canonical coordinate and topology
Blender Z-up, meters, bilateral symmetry at neutral pose. One persistent vertex-ID topology at LOD0 for all supported body shapes. Define anatomical landmarks (ASIS, acromion, elbow epicondyles, wrist styloids, patella, malleoli, chin, nose, eye corners) and continuous edge-loop patches: torso/pelvis, neck/head, bilateral shoulders/arms/hands/five fingers, hips/legs/feet/five toes. Explicitly stitch branch loops with bridge faces, preserving winding; no overlapping islands. Eye sockets, mouth, nose and ear require separate topology audit; optional separate eyeballs/teeth are allowed as accessory objects, never substitutes for the continuous body surface. Prefer quads with limited extraordinary poles outside high-deformation creases.

## Rig and skinning
Reuse stable existing bone identifiers via an explicit versioned compatibility map. Include spine, clavicles, shoulder, upper/lower arms, twist bones, wrists, finger chains, hips, upper/lower legs, ankles, toes, neck, jaw and facial controls. Each vertex: nonnegative finite weights, <=4 influences in runtime GLB, sum approximately 1. Validate bind matrices and exported/reimported GLB animation. Blender constraints alone are insufficient for runtime joint limits.

## Parametric deformation
Height, mass, body build, limb ratios, shoulder/hip widths, muscle/fat distribution, face shape, jaw, nose, eyes, ears and age-related proportions are bounded controls. Morph deltas share identical vertex count/order and topology. Mass is an appearance input, not a physical simulation. Apply shape changes to rest geometry, bone lengths, bind poses and corrective targets consistently. Reject inversion, penetration, self-intersection and extreme unsupported parameter combinations rather than clamping silently. Image reference analysis estimates parameters only, not unconstrained reconstruction.

## Correctives
Pose-space corrective shape keys for shoulder elevation/rotation, elbow flexion, forearm pronation, hip flexion/abduction, knee flexion, ankle and neck. Evaluate representative combined poses and extreme legal limits. Blend correctives with stable rig binding; verify no candy-wrapper deformation or volume collapse. Bake or explicitly export runtime-compatible corrective behavior; GLB morph targets alone do not encode pose drivers.

## LOD
LOD0 full deformation loops and face/finger detail; LOD1 preserves silhouette, joint bends and skin weights; LOD2 reduced distant geometry. Every LOD independently rigged/validated, shared skeleton identity, bounded triangles, textures and morph memory. Do not assume arbitrary decimation preserves blendshapes. Generate LOD from controlled remeshing/retopology with explicit correspondence and error checks. Pixel 8a runtime performance must be measured on device; desktop CI is not a substitute.

## Independent CI jobs
1. topology: deterministic generation; one connected manifold body surface; quad ratio, winding, degenerates, anatomical landmark/loop presence, UV and geometry intersection tests.
2. rig: bone compatibility, bind matrices, weight sums and max influences, GLB round-trip.
3. parameters: boundary/pairwise body and face variation; topology invariant, joint alignment and no inverted faces.
4. correctives: neutral and extreme joint poses, silhouette/volume tests and animation bake.
5. render: neutral front, side and back PNG at consistent camera and light, plus joint-pose contact sheet; report with GLB, triangle counts, memory and image hashes.
6. review: human actual-image assessment, no auto approval. Record each failed cause and at most five manual regression attempts per candidate ID.

## Fail-closed promotion
All generated assets remain candidates with approved=false, placementAllowed=false, publicationAllowed=false. No object registry approval, 2D placement, 3D scene update, dev2 integration or public deployment until human photoreal review, structure/rig/animation and device gates pass. Preserve historical candidate IDs and regression counts. Do not modify DEV/STAGE/PROD/MAIN/OW or V1 originals.

## OSS provenance
Blender GPL-compatible workflow; any imported base meshes, textures, landmarks or statistical models require separately documented commercial-use rights and redistribution obligations. Do not assume that a free download is commercially reusable. Prefer original procedural mesh data and original authored textures.

## Current gap
The existing topology_base.py uses Blender Skin and has no finger/face loops, UV, armature or corrective morphs. It remains an unapproved prototype. A separate generator implementation and CI evidence are required before replacing it.
