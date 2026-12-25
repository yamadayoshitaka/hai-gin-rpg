"""Fail-closed commercial-use photographic PBR source manifest validation.

This module does not download images, infer rights, or mark assets approved.
"""
import hashlib
import struct
import json
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_LICENSES = {"CC0-1.0", "CC-BY-4.0"}
CHANNELS = ("baseColor", "normal", "roughness")
SURFACES = ("bark", "foliage")


def validate_bundle(directory):
    root = Path(directory).resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    evidence = []
    for surface in SURFACES:
        record = manifest[surface]
        license_id = record["license"]
        if license_id not in ALLOWED_LICENSES:
            raise ValueError(f"{surface}: unsupported or unverified license")
        url = record["sourceUrl"]
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"{surface}: HTTPS provenance URL required")
        if not record.get("author") or not record.get("sourceTitle"):
            raise ValueError(f"{surface}: author and source title required")
        if license_id == "CC-BY-4.0" and not record.get("attribution"):
            raise ValueError(f"{surface}: CC-BY attribution required")
        textures = {}
        for channel in CHANNELS:
            entry = record["textures"][channel]
            relative = Path(entry["file"])
            file_path = (root / relative).resolve()
            if relative.is_absolute() or not file_path.is_relative_to(root):
                raise ValueError(f"{surface}/{channel}: unsafe texture path")
            if file_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                raise ValueError(f"{surface}/{channel}: image format required")
            raw = file_path.read_bytes()
            if len(raw) < 128:
                raise ValueError(f"{surface}/{channel}: missing/empty texture")
            if file_path.suffix.lower() == ".png":
                if raw[:8] != bytes.fromhex("89504e470d0a1a0a") or len(raw) < 24:
                    raise ValueError(f"{surface}/{channel}: invalid PNG signature")
                w, h = struct.unpack_from(">II", raw, 16)
                if not 1 <= w <= 8192 or not 1 <= h <= 8192:
                    raise ValueError(f"{surface}/{channel}: invalid PNG dimensions")
            elif file_path.suffix.lower() in {".jpg", ".jpeg"}:
                if not raw.startswith(bytes.fromhex("ffd8ff")) or not raw.endswith(bytes.fromhex("ffd9")):
                    raise ValueError(f"{surface}/{channel}: invalid JPEG markers")
            else:
                if raw[:4] != b"RIFF" or raw[8:12] != b"WEBP":
                    raise ValueError(f"{surface}/{channel}: invalid WebP signature")
            actual = hashlib.sha256(raw).hexdigest()
            if actual != entry["sha256"]:
                raise ValueError(f"{surface}/{channel}: hash mismatch")
            textures[channel] = {"file": str(relative), "sha256": actual}
        evidence.append({"surface": surface, "license": license_id,
                         "sourceUrl": url, "author": record["author"],
                         "sourceTitle": record["sourceTitle"],
                         "attribution": record.get("attribution", ""),
                         "textures": textures})
    # Synthetic CI textures validate packing and file hashes, never photo realism.
    synthetic = any(
        urlparse(source["sourceUrl"]).hostname in {"example.org", "example.com", "example.net"}
        or "synthetic" in source["sourceTitle"].lower()
        or "fixture" in source["sourceTitle"].lower()
        for source in evidence
    )
    # Provenance/format checks cannot establish that pixels are photographic or rights are genuine.
    # A reviewer must independently verify source, commercial-use terms and texture content.
    return {"pbrVerified": False, "syntheticFixture": synthetic,
            "requiresManualPhotoAndLicenseReview": True, "sources": evidence}


if __name__ == "__main__":
    import sys
    print(json.dumps(validate_bundle(sys.argv[1]), ensure_ascii=False, indent=2))
