import tempfile,unittest
from pathlib import Path
from PIL import Image
from compare_character_renders import compare
class CompareTests(unittest.TestCase):
 def test_output_unapproved_and_no_fake_score(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   for name in ("ref.png","render.png"):Image.new("RGB",(100,100),"grey").save(p/name)
   a=compare(p/"ref.png",p/"render.png",p/"comparison.png")
   self.assertFalse(a["approved"]);self.assertIsNone(a["review"]["similarity_score"])
   self.assertTrue((p/"comparison.png").exists())
   with self.assertRaises(FileExistsError):compare(p/"ref.png",p/"render.png",p/"comparison.png")
if __name__=="__main__":unittest.main()
