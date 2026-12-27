import unittest
from candidate_policy import candidate_decision, plan


class CandidatePolicyTest(unittest.TestCase):
    def test_new_and_rejected_below_limit(self):
        self.assertEqual(candidate_decision({}, "road"), ("NATURE_REBUILD_ROAD", "ELIGIBLE"))
        row = {"status": "candidate", "visualReview": "rejected", "photorealRevisionCycle": 4}
        self.assertEqual(candidate_decision({"NATURE_REBUILD_ROAD_REVISION": row}, "road"),
                         ("NATURE_REBUILD_ROAD_REVISION", "ELIGIBLE"))

    def test_no_overwrite_pending_or_fifth_attempt(self):
        for cycle, review, expected in [(4, "pending", "PENDING_VISUAL_REVIEW"),
                                        (5, "pending", "EXHAUSTED"),
                                        (5, "rejected", "EXHAUSTED"),
                                        (True, "rejected", "INVALID_REVISION_COUNT"),
                                        (6, "rejected", "INVALID_REVISION_COUNT")]:
            with self.subTest(cycle=cycle, review=review):
                row = {"status": "candidate", "visualReview": review, "photorealRevisionCycle": cycle}
                self.assertEqual(candidate_decision({"NATURE_REBUILD_ROAD_REVISION": row}, "road")[1], expected)

    def test_protect_approved_and_unknown(self):
        for row, expected in [({"status": "approved"}, "PROTECTED_APPROVED"),
                              ({"status": "candidate", "approved": True}, "PROTECTED_APPROVED"),
                              ({"status": "candidate", "registrationReady": True}, "PROTECTED_APPROVED"),
                              ({"status": "candidate", "photorealRevisionCycle": 1}, "UNKNOWN_REVIEW_STATE"),
                              ({"status": "candidate", "visualReview": "rejected"}, "INVALID_REVISION_COUNT"),
                              ({"status": "retired"}, "UNKNOWN_STATUS")]:
            self.assertEqual(candidate_decision({"NATURE_REBUILD_ROAD": row}, "road")[1], expected)

    def test_design_hold_never_consumes_next_revision(self):
        row={"status":"candidate","visualReview":"rejected","photorealRevisionCycle":3,"generationHoldReason":"source review required"}
        self.assertEqual(candidate_decision({"NATURE_REBUILD_ICE":row},"ice")[1],"DESIGN_HOLD")
        row["photorealRevisionCycle"]=5
        self.assertEqual(candidate_decision({"NATURE_REBUILD_ICE":row},"ice")[1],"EXHAUSTED")

    def test_visual_candidate_awaiting_seams_is_not_regenerated(self):
        for cycle in (4,5):
            row={"status":"candidate","visualReview":"seam_review_pending","photorealRevisionCycle":cycle}
            self.assertEqual(candidate_decision({"NATURE_REBUILD_LAVA":row},"lava")[1],"AWAITING_SEAM_QA")

    def test_duplicate_ids_or_keys_fail(self):
        with self.assertRaises(ValueError):
            plan({"items": [{"id": "a"}, {"id": "a"}]}, ["road"], ["road"])
        with self.assertRaises(ValueError):
            plan({"items": []}, ["road", "road"], ["road"])

    def test_current_master_policy_counts(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[3]
        registry = json.loads((root / "registry.json").read_text())
        recipes = json.loads(Path(__file__).with_name("recipes.json").read_text())["items"]
        keys = [r["key"] for r in recipes]
        decisions = plan(registry, keys, keys)
        self.assertEqual(len(decisions), len(keys))
        self.assertTrue(all(d["decision"] in {"ELIGIBLE", "EXHAUSTED", "PENDING_VISUAL_REVIEW", "PROTECTED_APPROVED", "DESIGN_HOLD", "AWAITING_SEAM_QA"} for d in decisions))


if __name__ == "__main__":
    unittest.main()
