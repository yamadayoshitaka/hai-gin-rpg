# DEV2 V2 actual-render photoreal audit — 2026-12-27

## Evidence and scope
- GitHub Actions successful run: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52115082295
- Downloaded all seven `dev2-v2-unapproved-visual-evidence-<lane>` ZIP artifacts from that run; reviewed 73 near-view PNGs as a contact sheet (includes repeated filenames/categories across artifact bundles). Review is of the actual CI-rendered images, not screenshots of the running game.
- **Human photoreal verdict: FAIL for the reviewed candidate set. No candidate may be promoted or written to 2D.** This is a batch-wide visual rejection; candidate-level approvals remain absent.

## Observed failure classes and repair direction
| Lane | Observed evidence | Required redesign |
|---|---|---|
| terrain | Dune/farmland flat beige, gravel/ash blank white, moss flat green; revision evidence is not sufficient to claim photoreal | Ground-specific PBR albedo/normal/roughness, microdisplacement, irregular scatter, biome transitions and consistent texel density |
| relief | Boulder, giant boulder, plateau, ridge and snow mountain render as near-identical smooth white mounds; valley/pass look like white ridges | Distinct silhouettes and geological stratification, erosion/noise with physically plausible scale, rock/snow material differentiation, ambient occlusion |
| vegetation | Moss/fallen leaves read as tiny green symbols; reed/fern lack convincing natural density; dead trees resemble wooden posts | Species-specific branch/leaf meshes, bark/leaf textures, instanced irregular density, near/mid/far LOD and alpha-safe leaf geometry |
| water | Ocean/lake/pond are opaque cyan planes; river/coastal objects have bright white tube-like edges | Water shading with reflections, transparency/roughness variation, natural shore geometry and foam only where appropriate |
| road | Road/path surfaces nearly bare tan squares; bridges and road cuts simplified rail structures | Surface wear, ruts, gravel, bank blending, plausible bridge details, physically sized rails |
| transition | Grass/soil/rock changes look like flat bright green/blue tiles and discrete white blocks | Gradient material masks, blend geometry and shoreline/terrain continuity |
| detail | Cave entrance resembles a torus arch; cave walls are pebble scatter, driftwood is simple sticks | Cave geometry and rocky overhang, material breakup, wood grain and erosion-aware placement |

## QA policy
- Existing image contrast/entropy and mobile static checks are technical screens only; passing them must not be reported as photoreal approval.
- Do not silently consume five human-review attempts for automatically generated revisions.
- Each new candidate must be rendered in three views and compared against licensed photographic references. Review actual PNGs, document candidate-specific failure and cause, fix geometry/material, and repeat (max five human-reviewed attempts).
- No approval, registry promotion, 2D save, or 3D publication occurred in this audit.
