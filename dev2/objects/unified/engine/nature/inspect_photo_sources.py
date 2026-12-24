"""Download and inspect ambientCG photographed foliage source archives.

Only records evidence; never creates an alpha atlas, GLB, registry item or approval.
"""
import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def inspect(asset, output):
    if asset not in ("Foliage005", "Foliage007", "Foliage008"):
        raise ValueError("only explicitly researched photo source candidates permitted")
    url = f"https://ambientcg.com/get?file={asset}_1K-JPG.zip"
    request = urllib.request.Request(url, headers={"User-Agent": "SILVER-REIGN-DEV2/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read(24 * 1024 * 1024 + 1)
    if len(raw) > 24 * 1024 * 1024:
        raise ValueError("archive over 24 MiB")
    if not zipfile.is_zipfile(io.BytesIO(raw)):
        raise ValueError("download is not a ZIP")
    maps = []
    visual_maps = {}
    seen_roles = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            if entry.file_size > 16 * 1024 * 1024:
                raise ValueError("oversized source map")
            name = Path(entry.filename).name
            if not name.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            data = archive.read(entry)
            with Image.open(io.BytesIO(data)) as image:
                image.load()
                role = next((r for r in ("Color", "Opacity", "Alpha") if r.lower() in name.lower()), None)
                if role:
                    key = role.lower()
                    if key in seen_roles:
                        raise ValueError(f"{asset}: ambiguous duplicate {key} maps")
                    seen_roles.add(key)
                    visual_maps[key] = image.copy()
                maps.append({"name": name, "size": list(image.size),
                             "mode": image.mode, "sha256": hashlib.sha256(data).hexdigest()})
    opacity = [m for m in maps if "opacity" in m["name"].lower() or "alpha" in m["name"].lower()]
    if "color" not in visual_maps or not ("opacity" in visual_maps or "alpha" in visual_maps):
        raise ValueError(f"{asset}: source ZIP lacks Color or Opacity map; visual review cannot proceed")
    output.mkdir(parents=True, exist_ok=True)
    metrics = None
    if "color" in visual_maps and ("opacity" in visual_maps or "alpha" in visual_maps):
        color = visual_maps["color"].convert("RGB")
        mask = visual_maps.get("opacity", visual_maps.get("alpha")).convert("L")
        if color.size != mask.size:
            raise ValueError("color/opacity dimensions mismatch")
        histogram = mask.histogram()
        pixels = mask.width * mask.height
        if mask.getextrema()[0] == mask.getextrema()[1]:
            raise ValueError(f"{asset}: opacity map has no silhouette contrast")
        metrics = {"min": mask.getextrema()[0], "max": mask.getextrema()[1],
                   "fractionTransparentBelow32": sum(histogram[:32]) / pixels,
                   "fractionOpaqueAbove223": sum(histogram[224:]) / pixels,
                   "fractionIntermediate": sum(histogram[32:224]) / pixels}
        composite = Image.new("RGB", color.size, (105, 105, 105))
        composite.paste(color, (0, 0), mask)
        for suffix, img in (("color", color), ("opacity", mask), ("composite", composite)):
            preview = img.copy()
            preview.thumbnail((768, 768))
            preview.save(output / f"{asset}-{suffix}-preview.png", optimize=True)
    report = {
        "asset": asset, "sourceUrl": url, "license": "CC0-1.0",
        "licenseUrl": "https://ambientcg.com/license",
        "archiveSha256": hashlib.sha256(raw).hexdigest(),
        "maps": maps, "opacityMapPresent": bool(opacity),
        "opacityMetrics": metrics,
        "visualEvidenceFiles": [f"{asset}-{r}-preview.png" for r in ("color", "opacity", "composite")] if metrics else [],
        "standaloneSilhouetteVerified": False,
        "atlasManifestValidated": False,
        "approved": False,
    }
    (output / f"{asset}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--assets", nargs="+", default=["Foliage008"])
    args = parser.parse_args()
    for name in args.assets:
        inspect(name, args.output)
