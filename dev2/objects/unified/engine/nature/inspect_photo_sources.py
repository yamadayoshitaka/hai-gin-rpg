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
                maps.append({"name": name, "size": list(image.size),
                             "mode": image.mode, "sha256": hashlib.sha256(data).hexdigest()})
    opacity = [m for m in maps if "opacity" in m["name"].lower() or "alpha" in m["name"].lower()]
    report = {
        "asset": asset, "sourceUrl": url, "license": "CC0-1.0",
        "licenseUrl": "https://ambientcg.com/license",
        "archiveSha256": hashlib.sha256(raw).hexdigest(),
        "maps": maps, "opacityMapPresent": bool(opacity),
        "standaloneSilhouetteVerified": False,
        "atlasManifestValidated": False,
        "approved": False,
    }
    output.mkdir(parents=True, exist_ok=True)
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
