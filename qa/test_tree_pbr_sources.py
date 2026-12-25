import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from tree_pbr_sources import validate_bundle


class PBRSourceTests(unittest.TestCase):
    def make_bundle(self, root):
        textures = {}
        for channel in ("baseColor", "normal", "roughness"):
            raw = b"image-provenance-fixture" * 12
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
            self.assertTrue(validate_bundle(root)["pbrVerified"])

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
