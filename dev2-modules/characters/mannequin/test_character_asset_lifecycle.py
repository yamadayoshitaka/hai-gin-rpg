import unittest
from character_asset_lifecycle import plan

class TestLifecycle(unittest.TestCase):
    def setUp(self):
        self.manifest = {"character_id":"female-reference-mannequin-001","owned_files":["lod0.glb","params.json","previews/front.png"],"shared_references":["common-rig.glb"]}
    def test_only_owned_paths(self):
        result=plan(self.manifest)
        self.assertEqual(len(result["delete_candidates"]),3)
        self.assertTrue(result["dry_run"])
        self.assertEqual(result["shared_assets_preserved"],["common-rig.glb"])
    def test_unsafe_paths_rejected(self):
        for path in ("../../registry.json","/etc/passwd","../a","a/../b","a/./b","a\\\\b","","./a"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                plan({"character_id":"abc","owned_files":[path]})
    def test_unsafe_id_rejected(self):
        for cid in ("../abc","", "a/b", "a b", None):
            with self.subTest(cid=cid), self.assertRaises(ValueError):
                plan({"character_id":cid,"owned_files":["lod0.glb"]})
    def test_cross_character_reference_blocks(self):
        other={"character_id":"another","shared_references":["dev2-modules/characters/generated/female-reference-mannequin-001/lod0.glb"]}
        result=plan(self.manifest,[other])
        self.assertEqual(len(result["blocked_shared"]),1)
        self.assertEqual(len(result["delete_candidates"]),2)
    def test_external_reference_blocks(self):
        other={"character_id":"another","external_references":["dev2-modules/characters/generated/female-reference-mannequin-001/params.json"]}
        self.assertEqual(len(plan(self.manifest,[other])["blocked_shared"]),1)
    def test_does_not_mutate_manifest(self):
        original=list(self.manifest["owned_files"])
        plan(self.manifest)
        self.assertEqual(self.manifest["owned_files"],original)

if __name__=="__main__": unittest.main()
