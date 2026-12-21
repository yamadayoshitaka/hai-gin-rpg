"""Normalize reference images without object-specific assumptions."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageOps

def prepare(source, output):
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    raw = source.read_bytes()
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert("RGBA")
        image.save(output / "reference.png")
        metadata = {
            "schemaVersion": 1,
            "source": source.name,
            "sourceSha256": hashlib.sha256(raw).hexdigest(),
            "widthPx": image.width,
            "heightPx": image.height,
            "normalizedSha256": hashlib.sha256((output / "reference.png").read_bytes()).hexdigest(),
            "backgroundRemoved": False,
            "absoluteScaleKnown": False
        }
    (output / "reference.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output")
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output)))
