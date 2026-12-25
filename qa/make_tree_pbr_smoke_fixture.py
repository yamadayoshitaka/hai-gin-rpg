"""Synthetic PBR wiring test only. NOT photographic or licensable art evidence."""
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path


def png_rgb(width, height, rgb):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    pixels = b"".join(bytes([0]) + b"".join(bytes(((rgb[0]+x*13+y*7)%256, (rgb[1]+x*3+y*17)%256, (rgb[2]+x*11+y*5)%256)) for x in range(width)) for y in range(height))
    return (bytes.fromhex("89504e470d0a1a0a")
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels))
            + chunk(b"IEND", b""))


root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=True)
manifest = {}
for surface in ("bark", "foliage"):
    textures = {}
    for channel, color in (("baseColor", (75, 110, 45)), ("normal", (128, 128, 255)), ("roughness", (200, 200, 200))):
        name = f"{surface}-{channel}.png"
        raw = png_rgb(32, 32, color)
        (root / name).write_bytes(raw)
        textures[channel] = {"file": name, "sha256": hashlib.sha256(raw).hexdigest()}
    manifest[surface] = {
        "license": "CC0-1.0",
        "sourceUrl": "https://example.org/synthetic-ci-fixture",
        "author": "SILVER REIGN CI",
        "sourceTitle": "Synthetic procedural CI fixture (NOT a real photo PBR asset)",
        "textures": textures,
    }
(root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
print("SYNTHETIC_ONLY_NOT_REAL_PHOTO_PBR")
