"""Unit regressions for the fail-closed vegetation atlas preflight."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from validate_vegetation_atlas import validate


class AtlasPreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        Image.new("RGB", (512, 512), (48, 105, 30)).save(self.root / "color.png")
        alpha = Image.new("L", (512, 512), 255)
        alpha.paste(0, (0, 0, 200, 512))
        alpha.save(self.root / "alpha.png")
        self.data = {
            "assetId": "PHOTO_GRASS_TEST", "sourceUrl": "https://example.org/source",
            "author": "test fixture", "license": "CC0-1.0",
            "licenseUrl": "https://example.org/license",
            "commercialUse": True, "redistribution": True, "modification": True,
            "captureMethod": "photography", "retrievedAt": "2026-12-25",
            "regions": [{"uv": [0.0, 0.0, 1.0, 1.0]}],
            "images": {
                key: {"file": key + ".png", "sha256": hashlib.sha256((self.root / (key + ".png")).read_bytes()).hexdigest()}
                for key in ("color", "alpha")
            },
        }

    def check(self):
        path = self.root / "manifest.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        return validate(path)

    def test_valid_photo_atlas(self):
        self.assertEqual(self.check(), "PHOTO_GRASS_TEST")

    def test_accepts_photometric_stereo(self):
        self.data["captureMethod"] = "photometric_stereo"
        self.assertEqual(self.check(), "PHOTO_GRASS_TEST")

    def test_rejects_unverified_commercial_rights(self):
        self.data["commercialUse"] = False
        with self.assertRaisesRegex(ValueError, "commercialUse"):
            self.check()

    def test_rejects_procedural_source(self):
        self.data["captureMethod"] = "procedural"
        with self.assertRaisesRegex(ValueError, "photograph"):
            self.check()

    def test_rejects_changed_bytes(self):
        self.data["images"]["color"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.check()

    def test_rejects_path_escape(self):
        self.data["images"]["alpha"]["file"] = "../alpha.png"
        with self.assertRaisesRegex(ValueError, "escapes"):
            self.check()

    def test_rejects_missing_atlas_regions(self):
        self.data.pop("regions")
        with self.assertRaisesRegex(ValueError, "regions"):
            self.check()

    def test_rejects_out_of_bounds_atlas_regions(self):
        self.data["regions"] = [{"uv": [-0.1, 0.0, 1.0, 1.0]}]
        with self.assertRaisesRegex(ValueError, "region UV bounds"):
            self.check()

    def test_rejects_opaque_alpha(self):
        Image.new("L", (512, 512), 255).save(self.root / "alpha.png")
        self.data["images"]["alpha"]["sha256"] = hashlib.sha256((self.root / "alpha.png").read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "transparent and opaque"):
            self.check()


if __name__ == "__main__":
    unittest.main()
