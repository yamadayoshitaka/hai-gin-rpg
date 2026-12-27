import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from fetch_sources import verify_source, source_url, recipe_sources


class SourceCacheTest(unittest.TestCase):
    def fixture(self, folder):
        asset="Rock051"
        rows={}
        for key in ("color","normal","roughness","height"):
            p=folder/(key+".jpg")
            Image.new("RGB",(512,512),(120,130,140)).save(p)
            rows[key]={"file":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"dimensions":[512,512]}
        data={"asset":asset,"source":source_url(asset),"license":"CC0-1.0","archiveSha256":"a"*64,"images":rows}
        (folder/"source.json").write_text(json.dumps(data))
        return data

    def test_valid_cache_and_tampered_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            self.fixture(folder)
            self.assertEqual(verify_source(folder,"Rock051")["asset"],"Rock051")
            (folder/"normal.jpg").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                verify_source(folder,"Rock051")

    def test_reject_generated_or_missing_maps(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            data=self.fixture(folder)
            data["license"]="original-generated-by-project"
            (folder/"source.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                verify_source(folder,"Rock051")
            data=self.fixture(folder)
            del data["images"]["height"]
            (folder/"source.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                verify_source(folder,"Rock051")

    def test_reject_unsafe_cache_path_and_wrong_asset(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            data=self.fixture(folder)
            data["images"]["color"]["file"]="../color.jpg"
            (folder/"source.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                verify_source(folder,"Rock051")
            with self.assertRaises(ValueError):
                verify_source(folder,"Ground025")

    def test_extra_sources(self):
        self.assertEqual(recipe_sources({"source":"Ground053","additionalSources":["LeafSet030"]}),["Ground053","LeafSet030"])


if __name__=="__main__":
    unittest.main()
