import tempfile, unittest, json
from pathlib import Path
from register_reference import register, BASE_ID

class ReferenceIntakeTests(unittest.TestCase):
    def test_registration_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); img=root/"reference.png"
            img.write_bytes(b"\x89PNG\r\n\x1a\n"+b"placeholder")
            out=root/"candidate"
            with self.assertRaises(ValueError):register(img,"female_001",out,False)
            m=register(img,"female_001",out,True)
            self.assertEqual(m["baseline_id"],BASE_ID)
            self.assertFalse(m["quality"]["approved"])
            self.assertFalse(m["placementAllowed"])
            self.assertFalse(m["publicationAllowed"])
            with self.assertRaises(FileExistsError):register(img,"female_001",out,True)
    def test_invalid_id(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ref.png";p.write_bytes(b"\x89PNG\r\n\x1a\n"+"x".encode())
            with self.assertRaises(ValueError):register(p,"../other",Path(d)/"out",True)
if __name__=="__main__":unittest.main()
