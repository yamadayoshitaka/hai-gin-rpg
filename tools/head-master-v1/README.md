# SILVER REIGN – Head common master v1 (DEV candidate)

Scope: head, face, neck, hair and head accessories only. No body/clothing.
Independent static GLB groups share the same origin; skin is continuous and includes logical facial regions rather than separate seams. This initial master is not a production-approved likeness. The reference is user-provided Reina 11354 (1536×1024, SHA256 2244373ad92e97a755c595e46139e4fa757df21e1e47abf18688dd6f5a1452de). Native landmarks are manually traced. Front, oblique right, right and rear closeups are available, left only in small full-body scale. Absolute dimensions are estimated. License/rights metadata must be confirmed before release.

## Reproduction
Blender 4.x, Python/NumPy bundled with Blender; no paid API.
```sh
blender -b -t 4 --python-exit-code 1 -P build.py -- assembly.json output
python verify.py output
blender -b -t 4 --python-exit-code 1 -P collision_review.py -- output
blender -b -t 4 --python-exit-code 1 -P build.py -- variant_test.json variant --no-render
python verify.py variant
```
The reference maps in reference/ are sampled from the native original. The original is needed only for re-analysis (see analyze_reference.py). The GLB coordinate convention uses the Blender-to-glTF standard conversion. The dimension report is in Blender coordinates (meters). The group override values and limits are in assembly.json; copy the JSON for individual characters. This is a fixed parametric starting topology, not automatic recognition of arbitrary new characters; spline-based hair groups are authored in the generator. The assembly metadata records actual geometry bounds, provisional attachments, roots, transforms, and hashes. Do not apply transforms again to world-positioned GLBs.

## Quality gate
See quality_gate.json. Candidate only: no claimed reference IoU, realistic likeness, 52 morphs, rig, dynamic physics, automated master-menu integration, LOD or Pixel 8a performance. No auto-registration for production. Review the face, hair flow, temples and rear volume before approving. All changes confined to an independent DEV directory.
