"""Fail-closed unit tests for the single 2D map placement approval gate."""
import unittest
from release_gate import assert_placeable_asset, assert_revision_state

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

    def test_revision_graduation_does_not_bypass_full_gate(self):
        row={'id':'replacement','categoryId':'map_tile','status':'candidate','active':False,'approved':False}
        assert_revision_state({'replacement':row},row)
        approved={**row,'status':'approved','active':True,'approved':True}
        with self.assertRaises(AssertionError):assert_revision_state({'replacement':approved},approved)
        approved['qualityReview']={**dict.fromkeys(('photorealistic','geometry','pbrMaterials','seams','mobilePerformance'),True),'evidence':'fixture only'}
        assert_revision_state({'replacement':approved},approved)

    def test_missing_id_rejected(self):
        with self.assertRaises(AssertionError):
            assert_placeable_asset({}, "MISSING")

if __name__ == "__main__":
    unittest.main()
