"""Fetch CC0 source and create a SHA256-checked, UNAPPROVED Foliage007 prototype atlas."""
import argparse
import hashlib
import io
import time
import json
import urllib.request
import urllib.error
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

SOURCE = "https://ambientcg.com/get?file=Foliage007_1K-JPG.zip"
EXPECTED_ARCHIVE_SHA256 = "b7c158685cc9b3256f565e054fda8655289ed7266d6319b93ab38f6311453323"


def prepare(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "SILVER-REIGN-DEV2/1.0"})
    raw = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                raw = response.read(24 * 1024 * 1024 + 1)
            break
        except (TimeoutError, urllib.error.URLError, ConnectionError):
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    if len(raw) > 24 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != EXPECTED_ARCHIVE_SHA256:
        raise ValueError("source archive exceeds limit or differs from reviewed source SHA256")
    maps = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for entry in z.infolist():
            if entry.is_dir() or entry.file_size > 16 * 1024 * 1024:
                continue
            name = Path(entry.filename).name.lower()
            if name.endswith((".jpg", ".png")):
                for role in ("color", "opacity"):
                    if role in name:
                        if role in maps:
                            raise ValueError("ambiguous duplicate map: " + role)
                        maps[role] = z.read(entry)
    if set(maps) != {"color", "opacity"}:
        raise ValueError("missing required photographed maps")
    with Image.open(io.BytesIO(maps["color"])) as img:
        color = img.convert("RGB")
    with Image.open(io.BytesIO(maps["opacity"])) as img:
        alpha = img.convert("L")
    if color.size != alpha.size or min(color.size) < 512:
        raise ValueError("invalid source dimensions")
    color.save(out / "color.png")
    alpha.save(out / "alpha.png")
    # Bake the photographed color and opacity into one RGBA texture for glTF.
    # Separate opacity Math nodes are not reliably exported as baseColor alpha.
    rgba = color.copy().convert("RGBA")
    rgba.putalpha(alpha.point(lambda v: 255 if v > 97 else 0))
    rgba.save(out / "color-alpha.png")

    # Foliage007 consists of three photographed clusters per row and three rows.
    # The old four vertical strips clipped stems and combined unrelated plants.
    # Keep each complete photographed cluster within its own atlas rectangle.
    regions = []
    w, h = alpha.size
    x_edges = (0, round(w * 350 / 1024), round(w * 650 / 1024), w)
    y_edges = (0, round(h * 345 / 1024), round(h * 685 / 1024), h)
    for row in range(3):
        for col in range(3):
            x0, x1 = x_edges[col], x_edges[col + 1]
            y0, y1 = y_edges[row], y_edges[row + 1]
            crop = alpha.crop((x0, y0, x1, y1))
            mask = crop.point(lambda v: 255 if v > 160 else 0)
            if sum(mask.histogram()[255:]) < 100:
                continue
            bbox = mask.getbbox()
            if not bbox:
                continue
            bx0, by0, bx1, by1 = bbox
            pad = 5
            left, right = max(x0, x0 + bx0 - pad), min(x1, x0 + bx1 + pad)
            top, bottom = max(y0, y0 + by0 - pad), min(y1, y0 + by1 + pad)
            width_px, height_px = right - left, bottom - top
            if width_px < 20 or height_px < 35:
                continue
            regions.append({"uv": [left / w, 1 - bottom / h, right / w, 1 - top / h],
                            "aspectRatio": width_px / height_px,
                            "pixelBounds": [left, top, right, bottom],
                            "sourceGrid": [row, col]})
    if len(regions) < 6:
        raise ValueError("photographed atlas has too few complete plant clusters")

    manifest = {
        "assetId": "NATURE_PHOTO_FOLIAGE007_PROTOTYPE",
        "sourceUrl": SOURCE, "author": "ambientCG",
        "license": "CC0-1.0", "licenseUrl": "https://ambientcg.com/license",
        "commercialUse": True, "redistribution": True, "modification": True,
        "captureMethod": "photography",
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "sourceArchiveSha256": EXPECTED_ARCHIVE_SHA256,
        "images": {key: {"file": filename, "sha256": hashlib.sha256((out / filename).read_bytes()).hexdigest()}
                   for key, filename in (("color", "color.png"), ("alpha", "alpha.png"))},
        "regions": regions, "approved": False,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.output), indent=2))
