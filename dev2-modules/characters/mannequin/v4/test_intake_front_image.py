import tempfile,unittest
from pathlib import Path
from PIL import Image
from intake_front_image import intake
class IntakeTests(unittest.TestCase):
    def test_image_only_creates_internal_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.webp"
            Image.new("RGB",(300,400),(127,90,80)).save(p)
            r=intake(p,Path(d)/"output")
            self.assertFalse(r["approval"])
            self.assertTrue((Path(d)/"output"/"reference_front.png").is_file())
            self.assertTrue((Path(d)/"output"/"reference.internal.json").is_file())
    def test_small_image_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"small.png";Image.new("RGB",(40,40)).save(p)
            with self.assertRaises(ValueError):intake(p,Path(d)/"out")
if __name__=="__main__":unittest.main()
