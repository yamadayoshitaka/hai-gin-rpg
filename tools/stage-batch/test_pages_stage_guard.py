import json
import struct
import tempfile
import unittest
from pathlib import Path
from pages_stage_guard import check

class StageGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.model={"id":"castle-grand-hall-v1","url":"castle.glb","state_variants":{"aged":"aged.glb"},"lod_variants":{"lod-mid":"mid.glb"}}
        self.catalog([self.model])
        for name in ("castle.glb","aged.glb","mid.glb"):
            (self.root/name).write_bytes(struct.pack("<4sII",b"glTF",2,20)+b"12345678")
    def catalog(self,models):
        (self.root/"review-catalog.json").write_text(json.dumps({"models":models}))
    def test_complete(self):
        self.assertEqual(check(self.root),3)
    def test_missing_variant(self):
        (self.root/"aged.glb").unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):check(self.root)
    def test_corrupt_header(self):
        (self.root/"mid.glb").write_bytes(b"wrong"*4)
        with self.assertRaisesRegex(ValueError,"Invalid GLB"):check(self.root)
    def test_traversal(self):
        self.model["url"]="../escape.glb";self.catalog([self.model])
        with self.assertRaisesRegex(ValueError,"Missing or invalid"):check(self.root)
    def test_empty(self):
        self.catalog([])
        with self.assertRaisesRegex(ValueError,"Empty"):check(self.root)
    def test_non_castle_partial(self):
        self.model["id"]="road";self.catalog([self.model])
        self.assertEqual(check(self.root,require_castle=False),3)
        with self.assertRaisesRegex(ValueError,"Castle missing"):check(self.root)
    def test_duplicate_reference(self):
        self.model["lod_variants"]["duplicate"]="mid.glb";self.catalog([self.model])
        self.assertEqual(check(self.root),3)
    def test_truncated_length(self):
        p=self.root/"castle.glb";p.write_bytes(p.read_bytes()+b"extra")
        with self.assertRaisesRegex(ValueError,"Invalid GLB"):check(self.root)
