"""Offline regression: photographed foliage evidence must include viewable pixels."""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from inspect_photo_sources import inspect


class SourceInspectionTest(unittest.TestCase):
    def test_emits_image_previews_without_approving_source(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            for name, mode, color in (
                ("Foliage005_1K-JPG_Color.jpg", "RGB", (50, 110, 45)),
                ("Foliage005_1K-JPG_Opacity.jpg", "L", 128),
            ):
                img = Image.new(mode, (16, 8), color)
                if mode == "L":
                    for x in range(8):
                        for y in range(8):
                            img.putpixel((x, y), 0)
                data = io.BytesIO()
                img.save(data, format="JPEG")
                z.writestr(name, data.getvalue())

        class Response:
            def __enter__(self):
                return io.BytesIO(stream.getvalue())
            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp, patch(
            "inspect_photo_sources.urllib.request.urlopen", return_value=Response()
        ):
            out = Path(tmp)
            report = inspect("Foliage005", out)
            self.assertTrue(report["opacityMapPresent"])
            self.assertFalse(report["standaloneSilhouetteVerified"])
            self.assertFalse(report["approved"])
            self.assertEqual(len(report["visualEvidenceFiles"]), 3)
            for filename in report["visualEvidenceFiles"]:
                with Image.open(out / filename) as image:
                    self.assertEqual(image.size, (16, 8))
            self.assertIsNotNone(report["opacityMetrics"])
            self.assertEqual(json.loads((out / "Foliage005.json").read_text())["approved"], False)

    def test_missing_opacity_fails_closed(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            img = Image.new("RGB", (16, 8), (30, 90, 30))
            data = io.BytesIO()
            img.save(data, format="JPEG")
            z.writestr("Foliage005_1K-JPG_Color.jpg", data.getvalue())

        class Response:
            def __enter__(self):
                return io.BytesIO(stream.getvalue())
            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp, patch(
            "inspect_photo_sources.urllib.request.urlopen", return_value=Response()
        ):
            with self.assertRaisesRegex(ValueError, "lacks Color or Opacity"):
                inspect("Foliage005", Path(tmp))
            self.assertFalse((Path(tmp) / "Foliage005.json").exists())


if __name__ == "__main__":
    unittest.main()
