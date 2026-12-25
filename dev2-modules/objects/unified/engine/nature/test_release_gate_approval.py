"""Fail-closed unit tests for the single 2D map placement approval gate."""
import unittest
from release_gate import assert_placeable_asset

class PlacementGateTests(unittest.TestCase):
    def test_approved_active_object_allowed(self):
        assert_placeable_asset({"GOOD":{"status":"approved","approved":True,"active":True}}, "GOOD")

    def test_all_unapproved_variants_rejected(self):
        cases = [
            {"status":"candidate","approved":False,"active":False},
            {"status":"candidate","approved":True,"active":True},
            {"status":"approved","approved":False,"active":True},
            {"status":"approved","approved":True,"active":False},
            {"status":"disabled","approved":True,"active":True},
            {"status":"approved","approved":True},
            {"status":"approved","active":True},
        ]
        for asset in cases:
            with self.subTest(asset=asset):
                with self.assertRaisesRegex(AssertionError,"2D placement requires active approved asset"):
                    assert_placeable_asset({"BAD":asset}, "BAD")

    def test_map_tile_requires_real_quality_evidence(self):
        base={'status':'approved','approved':True,'active':True,'categoryId':'map_tile'}
        with self.assertRaisesRegex(AssertionError,'evidenced photoreal quality'):
            assert_placeable_asset({'TILE':base},'TILE')
        review={'photorealistic':True,'geometry':True,'pbrMaterials':True,'seams':True,'mobilePerformance':True,'evidence':'reviewed GLB and image evidence'}
        assert_placeable_asset({'TILE':{**base,'qualityReview':review}},'TILE')
        for missing in review:
            bad={**review};bad.pop(missing)
            with self.subTest(missing=missing):
                with self.assertRaisesRegex(AssertionError,'evidenced photoreal quality'):
                    assert_placeable_asset({'TILE':{**base,'qualityReview':bad}},'TILE')

    def test_missing_id_rejected(self):
        with self.assertRaises(AssertionError):
            assert_placeable_asset({}, "MISSING")

if __name__ == "__main__":
    unittest.main()
