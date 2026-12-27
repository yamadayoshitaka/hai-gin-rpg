import tempfile,unittest,json,hashlib
from pathlib import Path
from prepare_character_candidate import prepare
class PipelineTests(unittest.TestCase):
 def test_prepare_with_real_named_schema(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);im=p/"reference.png";im.write_bytes(b"\x89PNG\r\n\x1a\n"+b"test")
   m={"baseline_id":"dev2-anatomical-mannequin-v4-baseline","rights_confirmed":True,
      "quality":{"approved":False},"publicationAllowed":False,"character_id":"female_001",
      "source_image":{"path":str(im),"sha256":hashlib.sha256(im.read_bytes()).hexdigest()}}
   (p/"manifest.json").write_text(json.dumps(m))
   (p/"schema.json").write_text(json.dumps({"nose-width":{"group":"nose","limits":[-1,1]}}))
   (p/"measurements.json").write_text(json.dumps({"measurements":{"nose_width_ratio":.23}}))
   out=p/"out";a=prepare(p/"manifest.json",p/"schema.json",out,p/"measurements.json")
   self.assertEqual(a["mapped_morphs"],1);self.assertFalse(a["approved"])
   self.assertFalse(json.loads((out/"v4_candidate_preset.json").read_text())["hair"]["enabled"])
   with self.assertRaises(FileExistsError):prepare(p/"manifest.json",p/"schema.json",out,p/"measurements.json")
 def test_missing_image(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/"manifest.json").write_text(json.dumps({"baseline_id":"dev2-anatomical-mannequin-v4-baseline","rights_confirmed":True,"quality":{},"source_image":{"path":str(p/"absent.png"),"sha256":"0"}}))
   (p/"schema.json").write_text('{"x":{}}')
   with self.assertRaises(ValueError):prepare(p/"manifest.json",p/"schema.json",p/"out")
if __name__=="__main__":unittest.main()
