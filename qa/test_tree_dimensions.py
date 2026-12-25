import unittest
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
