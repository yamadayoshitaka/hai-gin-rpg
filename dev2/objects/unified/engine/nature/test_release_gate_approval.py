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

    def test_missing_id_rejected(self):
        with self.assertRaises(AssertionError):
            assert_placeable_asset({}, "MISSING")

if __name__ == "__main__":
    unittest.main()
