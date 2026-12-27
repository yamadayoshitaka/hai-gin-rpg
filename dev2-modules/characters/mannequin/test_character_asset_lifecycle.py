import unittest
from character_asset_lifecycle import plan
class TestLifecycle(unittest.TestCase):
 def test_only_owned_paths(self):
  m={"character_id":"female-reference-mannequin-001","owned_files":["lod0.glb","params.json"],"shared_references":["common-rig.glb"]}
  result=plan(m)
  self.assertEqual(len(result["delete_candidates"]),2)
  self.assertTrue(result["dry_run"])
  self.assertEqual(result["shared_assets_preserved"],["common-rig.glb"])
 def test_traversal_rejected(self):
  with self.assertRaises(ValueError):plan({"character_id":"abc","owned_files":["../../registry.json"]})
 def test_cross_character_reference_blocks(self):
  m={"character_id":"abc","owned_files":["lod0.glb"]}
  result=plan(m,[{"shared_references":["dev2-modules/characters/generated/abc/lod0.glb"]}])
  self.assertEqual(result["delete_candidates"],[])
if __name__=="__main__":unittest.main()
