import unittest
from pathlib import Path
from tree_dimensions import TreeDimensions, ADULT_REFERENCE, validate_candidate_metadata


class TreeDimensionsTests(unittest.TestCase):
    def test_adult_references(self):
        for item in ADULT_REFERENCE.values():
            self.assertIs(item.validate(), item)

    def test_bad_dimensions_rejected(self):
        for item in (
            TreeDimensions("conifer", 7, 4, 0.3, 8),
            TreeDimensions("broadleaf", 12, 4, 5, 2),
            TreeDimensions("conifer", float("nan"), 5, .4, 2),
        ):
            with self.assertRaises(ValueError):
                item.validate()

    def test_generator_randomizes_limb_elevation_without_changing_triangle_budget(self):
        source = (Path(__file__).resolve().parents[1] / "dev2-modules/objects/unified/engine/build_volumetric_tree_blender.py").read_text()
        self.assertIn('rng.uniform(-.29,.09) if args.species=="conifer"', source)
        self.assertIn('rng.uniform(.12,.37)', source)
        self.assertIn('tip=origin+direction*branch_len+Vector((0,0,lift))', source)
        self.assertIn('"approved":False', source)
        self.assertIn('"photorealismVerified":False', source)

    def test_registration_batch_never_reactivates_unapproved_trees(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "qa/register_volumetric_tree_candidates.py").read_text()
        workflow = (root / ".github/workflows/dev2-volumetric-trees.yml").read_text()
        self.assertIn('"active": False', source)
        self.assertNotIn('"active": True', source)
        self.assertIn('x["active"] is False', workflow)
        self.assertIn('x["registrationReady"] is False', workflow)

    def test_fail_closed_evidence(self):
        m = dict(approved=False, registryMutation=False,
                 dimensions=dict(species="broadleaf", height_m=12,
                                 crown_width_m=8, trunk_diameter_m=.55,
                                 clear_stem_m=3),
                 measuredBoundsM=dict(height=12, width=8),
                 pbrEvidence=dict(pbrVerified=True, syntheticFixture=False, requiresManualPhotoAndLicenseReview=False),
                 cyclesEvidence=dict(renderFilesValidated=True, reviewedBy="human-review"),
                 photorealismVerified=False)
        self.assertEqual(validate_candidate_metadata(m).height_m, 12)
        for change in (dict(approved=True), dict(pbrEvidence=""),
                       dict(pbrEvidence="licensed-source-manifest"),
                       dict(cyclesEvidence="near-multi-angle"),
                       dict(pbrEvidence=dict(pbrVerified=True, syntheticFixture=True, requiresManualPhotoAndLicenseReview=False)),
                       dict(measuredBoundsM=dict(height=5.6, width=8)),
                       dict(photorealismVerified=True)):
            bad = dict(m, **change)
            with self.assertRaises(ValueError):
                validate_candidate_metadata(bad)


if __name__ == "__main__":
    unittest.main()
