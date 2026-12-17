# Universal model studio v1 — DEV design supplement
## Requirements
Product 2 master menu shall support human, monster, building, prop, nature and equipment from four reference views. Preserve original resolution and existing masters. Reuse approved parts with per-instance dimensions, anchors and deformation. CPU-only runtime without paid AI APIs. Candidate outputs require review. Pixel 8a 60 FPS and 50% load reduction are targets, not measured results.
## Basic design
Browser reference registration (IndexedDB), local part registry, analysis, part matching, assembly, GLB export, structural and silhouette review, regression selection, LOD and candidate registration. Shared contract uses metres, degrees, Z-up; glTF export uses Y-up. Existing building compiler is Y-up. Existing head GLBs may be world-positioned and must not be transformed as local-origin assets without conversion.
## Detailed design
- references.mjs: original blobs, SHA256, four-view manifest.
- registry.mjs/master-panel.mjs: candidate CRUD and local persistence; approval and server sync pending.
- preprocess.py/measure.py/part_measure.py: masks, normalized dimensions, supplied part boxes; semantic recognition pending.
- part-match.mjs/assembly-plan.mjs: approved dimension match and translation-only anchors.
- export_assembly.py: Blender local-origin GLB assembly.
- quality_gate.py/render_masks.py/compare_masks.py/review_candidate.py: structural and aligned silhouette review.
- regression.py: immutable candidate selection, requires verified alignment.
- pipeline.mjs: versioned stage checkpoints; cross-run persistence pending.
- lod_plan.py: budgets only; actual simplification pending.
## Acceptance and outstanding work
All integration and browser tests pending. Need actual reference transfer, semantic segmentation, cross-view correspondence, camera alignment, curvature and deformation, rotation, collision, materials, actual LOD, master approval, end-to-end orchestration and independent human/monster/building tests. Do not report 95% silhouette or device performance until measured. No STAGE/PROD deployment. This supplement does not replace the main requirements/basic/detail documents.
