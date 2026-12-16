# P615 Hair quality lab

The ten supplied references are deliberately separate from prior character sources and are pinned by SHA-256. Three independent parts (Altea fringe, isolated braid, rear bun) have a true volume mesh preview and GLB export. Other character references are read-only until aligned and independently annotated; no other character's reference is silently substituted.

## Measured quality (512 px, CPU projection)
| Part | Iteration 1 | Iteration 2 | Relief silhouette-based preview |
|---|---:|---:|---:|
| Fringe | 80.8% | 92.6% | 97.9% |
| Braid | 84.9% | 85.4% | 98.9% |
| Bun | 84.0% | 90.7% | 99.3% |

These are **single-view geometry scores**, not full model accuracy. Source-projected appearance is reported separately and cannot count as independently reconstructed material. Relief backs are inferred, not measured. The lock and braid models currently start from reviewed guide paths and use the image mask and local flow for correction; they are not fully automatic semantic 3D extraction. Full 3D accuracy remains unscored pending calibrated independent views, visibility-aware part masks, surface/flow correspondence, and independent materials. The braid's three independent interwoven volumes still need better internal flow and cross-section fitting. No automatic promotion of these parts to an assembled character.

## Reproducible tests
```sh
python -m pip install Pillow
python p615-prepare-images.py . /tmp/p615-raw
node --max-old-space-size=4096 p615-test.mjs /tmp/p615-raw /tmp/p615-report.json
```
The runtime runs bounded candidate batches, retains the prior visible best, uses only one live WebGL canvas, and exports the actual mesh. Tests check finite vertices, valid triangle indices, nonzero depth, edge closure, zero degenerate triangles, and reference-only state. Edge closure does not prove absence of intersections. Independent browser tests exercise the genuine WebGL capture, GLB export, mobile layout and non-regression.
