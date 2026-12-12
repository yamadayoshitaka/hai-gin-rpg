import unittest,tempfile,json,struct
from pathlib import Path
from register_models import inspect,register
from building_layout import validate
class ReviewTests(unittest.TestCase):
    def test_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);payload=json.dumps({"asset":{"version":"2.0"},"meshes":[{}],"animations":[{"name":"wind"}]}).encode()
            payload+=b" "*(-len(payload)%4)
            p=root/"tree.glb";p.write_bytes(struct.pack("<4sII",b"glTF",2,20+len(payload))+struct.pack("<I4s",len(payload),b"JSON")+payload)
            self.assertEqual(inspect(p)["animations"],["wind"])
            self.assertEqual(register(root),[])
            self.assertEqual(len(json.loads((root/"review-catalog.json").read_text())["models"]),1)
            p.write_bytes(b"bad")
            self.assertEqual(len(register(root)),1)
    def test_layout(self):
        opening={"side":"south","offset":1,"width":1,"height":2}
        spec={"family":"house","exterior":"timber","interior":"single_room","footprint":[4,4],"floors":[{"level":0,"rooms":[{"id":"room","rect":[0,0,4,4]}],"exterior_openings":[opening],"interior_boundary_openings":[dict(opening)]}]}
        self.assertEqual(validate(spec)["rooms"],1)
        spec["floors"][0]["interior_boundary_openings"][0]["offset"]=2
        with self.assertRaises(ValueError):validate(spec)
if __name__=="__main__":unittest.main()
