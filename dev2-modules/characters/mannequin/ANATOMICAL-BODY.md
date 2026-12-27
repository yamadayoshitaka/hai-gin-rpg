# Anatomical unarmored male/female base-body contract (2026-12-27)

## User-approved scope
Create unclothed, unequipped male and female humanoid base bodies. Do not generate or bake clothing, weapons, armor, hair or accessories into the body. Face identity generation remains deferred. The neutral body must support later modular overlays.

## Anatomy-first structure
- Distinguish anatomical skeleton reference from the *deformation armature*: there is no requirement for 206 independent animated bones.
- Model skull and mandible; seven cervical, twelve thoracic and five lumbar vertebral regions; ribcage/sternum; clavicle/scapula; pelvis/sacrum; humerus/radius/ulna; carpal/metacarpal/phalangeal regions; femur/patella/tibia/fibula; tarsal/metatarsal/toe regions as anatomical guides.
- Deformation armature should provide pelvis/root, lumbar/chest/neck/head, bilateral clavicle/scapula, upper/lower arm with forearm twist, wrists, finger chains, thighs, shins, ankle/foot/toe chains. Joint pivots must follow anatomy, with appropriate constraints and bend directions.
- Male and female neutral meshes have anatomically plausible skeletal and soft tissue differences, not a simple global scaling. Keep a compatible shared bone naming/retargeting convention.
- Weight-paint joints to preserve shoulder, elbow, hip, knee, ankle, neck, wrist and finger contours in flexion; add corrective shape keys where skin collapse occurs.
- Neutral A-pose, normalized units, clean UVs, skin PBR, collision proxy, and three LODs. Rig/skin must remain valid without clothing and with face texture placeholders.
- Anatomical skeleton can be stored as an optional debug visualization separate from the visible skin mesh and optimized runtime rig.

## QA
Check body proportions, left/right symmetry, joints/constraints, skinning and animation, anatomical range of motion, silhouette, UV seams, self-intersections, GLB export and mobile performance. Render front/side/back and joint flexion. No quality approval until actual rendered image review; max five revisions per candidate.
No official registry, map placement or publishing before approval. Protect old DEV/STAGE/PROD/MAIN/OW and originals.

## Status
Specification only; no body GLB or rig has been generated or validated by this change.
