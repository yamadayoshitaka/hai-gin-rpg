import hashlib
import json
import struct
import zlib
import tempfile
import unittest
from pathlib import Path
from tree_pbr_sources import validate_bundle


class PBRSourceTests(unittest.TestCase):
    def make_bundle(self, root):
        textures = {}
        for channel in ("baseColor", "normal", "roughness"):
            width, height = 8, 8
            def chunk(kind, data):
                return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
            pixels = b"".join(b"\\x00" + bytes([40, 110, 35]) * width for _ in range(height))
            raw = (bytes.fromhex("89504e470d0a1a0a")
                   + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                   + chunk(b"IDAT", zlib.compress(pixels))
                   + chunk(b"IEND", b""))
            raw += b" " * max(0, 128 - len(raw))
            name = channel + ".png"
            (root / name).write_bytes(raw)
            textures[channel] = {"file": name, "sha256": hashlib.sha256(raw).hexdigest()}
        item = {"license": "CC0-1.0", "sourceUrl": "https://example.org/asset",
                "author": "Test author", "sourceTitle": "Test source",
                "textures": textures}
        manifest = {"bark": item, "foliage": dict(item)}
        (root / "manifest.json").write_text(json.dumps(manifest))
        return manifest

    def test_valid_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_bundle(root)
            result = validate_bundle(root)
            self.assertFalse(result["pbrVerified"])
            self.assertTrue(result["syntheticFixture"])

    def test_real_looking_url_never_auto_approves_photo_or_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = self.make_bundle(root)
            for item in manifest.values():
                item["sourceUrl"] = "https://textures.example-assets.invalid/forest"
                item["sourceTitle"] = "Photographic bark and foliage"
            (root / "manifest.json").write_text(json.dumps(manifest))
            result = validate_bundle(root)
            self.assertFalse(result["pbrVerified"])
            self.assertFalse(result["syntheticFixture"])
            self.assertTrue(result["requiresManualPhotoAndLicenseReview"])

    def test_missing_provenance_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = self.make_bundle(root)
            m["bark"]["sourceUrl"] = ""
            (root / "manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                validate_bundle(root)

    def test_license_and_attribution_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = self.make_bundle(root)
            m["bark"]["license"] = "unknown"
            (root / "manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                validate_bundle(root)
            m["bark"]["license"] = "CC-BY-4.0"
            (root / "manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                validate_bundle(root)

    def test_tamper_and_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = self.make_bundle(root)
            (root / "normal.png").write_bytes(b"tampered" * 32)
            with self.assertRaises(ValueError):
                validate_bundle(root)
            m["bark"]["textures"]["normal"]["file"] = "../escape.png"
            (root / "manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                validate_bundle(root)


if __name__ == "__main__":
    unittest.main()
