#!/usr/bin/env python3
"""Create a human-review sheet for the six unapproved Cycles tree renders."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat

root = Path(sys.argv[1])
manifest = json.loads((root / "tree-manifest.json").read_text())
assert manifest["approved"] is False and manifest["registryMutation"] is False
items = {(x["name"], x["lod"]): x for x in manifest["models"]}
species = ("broadleaf_tree", "conifer_tree")
lods = ("near", "mid", "far")
sheet = Image.new("RGB", (3 * 360, 2 * 405), (29, 32, 37))
draw = ImageDraw.Draw(sheet)
metrics = []
low_contrast = []
for row, name in enumerate(species):
    for col, lod in enumerate(lods):
        item = items[name, lod]
        path = root / "renders" / (name + "-" + lod + ".png")
        with Image.open(path) as source:
            source.load()
            assert source.size == (480, 480) and source.format == "PNG"
            rgb = source.convert("RGB")
            # Reject uniformly blank renders; variation is not proof of photorealism.
            deviation = ImageStat.Stat(rgb.resize((64, 64))).stddev
            # Low contrast is a visual-QA failure, not an artifact-upload failure.
            # Preserve the evidence for inspection rather than discarding all renders.
            if max(deviation) <= 5:
                low_contrast.append(f"{name}/{lod}")
            image = rgb.resize((340, 340), Image.Resampling.LANCZOS)
            sheet.paste(image, (col * 360 + 10, row * 405 + 36))
        draw.text((col * 360 + 12, row * 405 + 10),
                  f"{name} / {lod} / {item['triangles']} triangles", fill="white")
        metrics.append({"name": name, "lod": lod, "rgbStdDev": [round(v, 2) for v in deviation]})
sheet.save(root / "tree-cycles-contact-sheet.png")
(root / "tree-render-metrics.json").write_text(json.dumps({
    "approved": False, "visualReviewPassed": False,
    "photorealismVerified": False, "lowContrastCandidates": low_contrast,
    "pbrInputSupplied": bool(manifest.get("pbrSourceUrl")),
    "pbrLicense": manifest.get("pbrLicense"),
    "qualityBlockers": (["LICENSED_PHOTOGRAPHIC_PBR_NOT_SUPPLIED"] if not manifest.get("pbrSourceUrl") else []) + (["LOW_CONTRAST_RENDER"] if low_contrast else []) + ["INDIVIDUAL_HUMAN_VISUAL_REVIEW_REQUIRED", "MOBILE_LOD_AND_SEAM_REGRESSION_REQUIRED"],
    "images": metrics
}, indent=2))
print(f"REVIEW REQUIRED: contact sheet archived; low contrast={low_contrast}; not approved")
