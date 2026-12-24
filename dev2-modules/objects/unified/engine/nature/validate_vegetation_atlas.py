"""Fail-closed provenance and alpha-map checks for new photographed vegetation atlases.

This is a preflight gate, NOT evidence of photoreal approval or an asset generator.
Usage: python validate_vegetation_atlas.py /path/to/atlas-manifest.json
"""
import argparse
import hashlib
import json
from pathlib import Path

REQUIRED = ("assetId", "sourceUrl", "author", "license", "licenseUrl",
            "commercialUse", "redistribution", "modification",
            "captureMethod", "retrievedAt", "images")
MAPS = ("color", "alpha")


def validate(manifest_path):
    path = Path(manifest_path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in data or data[k] in (None, "", [], {})]
    if missing:
        raise ValueError("missing required provenance: " + ", ".join(missing))
    for key in ("commercialUse", "redistribution", "modification"):
        if data[key] is not True:
            raise ValueError(key + " must be explicitly permitted")
    if data["captureMethod"] not in ("photography", "photogrammetry", "photometric_stereo"):
        raise ValueError("vegetation atlas must be documented as photograph-derived or photometric stereo")
    for key in ("sourceUrl", "licenseUrl"):
        if not isinstance(data[key], str) or not data[key].startswith("https://"):
            raise ValueError(key + " must be an HTTPS source")
    if not isinstance(data["images"], dict):
        raise ValueError("images must be a mapping")
    for key in MAPS:
        row = data["images"].get(key)
        if not isinstance(row, dict):
            raise ValueError("missing " + key + " image")
        name = row.get("file", "")
        if not isinstance(name, str) or not name:
            raise ValueError("missing " + key + " filename")
        image_path = (path.parent / name).resolve()
        if not image_path.is_relative_to(path.parent):
            raise ValueError("image escapes manifest directory")
        if not image_path.is_file():
            raise ValueError("missing image: " + name)
        expected = row.get("sha256", "")
        if not isinstance(expected, str) or len(expected) != 64:
            raise ValueError("invalid sha256 for " + key)
        actual = hashlib.sha256(image_path.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError("digest mismatch: " + key)
    regions = data.get("regions")
    if not isinstance(regions, list) or not regions:
        raise ValueError("regions must contain photographed leaf UV rectangles")
    for i, region in enumerate(regions):
        uv = region.get("uv") if isinstance(region, dict) else None
        if not isinstance(uv, list) or len(uv) != 4 or any(type(v) not in (float, int) for v in uv):
            raise ValueError(f"invalid atlas region UV: {i}")
        u0, v0, u1, v1 = uv
        if not (0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1):
            raise ValueError(f"invalid atlas region UV bounds: {i}")
    from PIL import Image
    with Image.open(path.parent / data["images"]["color"]["file"]) as color, Image.open(path.parent / data["images"]["alpha"]["file"]) as alpha:
        color.load()
        alpha.load()
        if color.size != alpha.size or min(color.size) < 512:
            raise ValueError("atlas color/alpha dimensions mismatch or under 512")
        if alpha.mode not in ("L", "LA", "RGBA"):
            raise ValueError("alpha map must contain an explicit opacity channel")
        samples = (alpha.getchannel("A") if alpha.mode in ("LA", "RGBA") else alpha).getextrema()
        if samples[0] >= 32 or samples[1] <= 223:
            raise ValueError("alpha map lacks both transparent and opaque regions")
    return data["assetId"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print("PHOTO_ATLAS_PROVENANCE_OK", validate(args.manifest))
