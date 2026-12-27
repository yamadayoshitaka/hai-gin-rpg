import tempfile,pathlib,unittest
from PIL import Image
from image_regression_batch import assess
class RegressionTests(unittest.TestCase):
 def test_regions_and_manual_gate(self):
  with tempfile.TemporaryDirectory() as td:
   d=pathlib.Path(td);ref=d/"ref.png";render=d/"render.png";mask=d/"eye.png";ledger=d/"ledger.json"
   Image.new("RGBA",(8,8),(180,120,90,255)).save(ref)
   Image.new("RGBA",(8,8),(170,120,90,255)).save(render)
   Image.new("L",(8,8),255).save(mask)
   result=assess(str(ref),str(render),{"eye.L":str(mask)},str(ledger),"female-test","first comparison")
   self.assertEqual(result["revision"],1)
   self.assertFalse(result["quality_approved"])
   with self.assertRaises(ValueError):assess(str(ref),str(render),{"eye.L":str(mask)},str(ledger),"female-test","without manual review")
 def test_generic_mode_cannot_enter_reference_scoring(self):
  with self.assertRaisesRegex(ValueError,"reference_candidate"):
   assess("missing.png","missing.png",{"head":"missing.png"},"missing-ledger.json","generic-001","mode guard",mode="generic_mannequin")
 def test_no_masks(self):
  with self.assertRaises(ValueError):assess("a","b",{},"ledger","id","note")
if __name__=="__main__":unittest.main()
