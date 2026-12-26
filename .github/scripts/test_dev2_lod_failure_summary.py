#!/usr/bin/env python3
"""Offline regression tests for the research-only LOD audit."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).with_name("dev2_lod_failure_summary.py")
spec = importlib.util.spec_from_file_location("dev2_lod_failure_summary", MODULE)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "rebuild-review.json"

    def review(self, mutate=None):
        data = {"asset": "fixture", "completed": True, "expectedParts": 1,
                "parts": [{"index": 0, "lods": [
                    {"level": level, "triangles": triangles, "budget": budget,
                     "budgetPassed": True, "silhouettePassed": True,
                     "silhouetteCoverageRatio": {"front": 0.75, "rear": 0.85}}
                    for level, triangles, budget in
                    [(0, 11000, 12000), (1, 3500, 4000), (2, 1200, 1500)]
                ]}]}
        if mutate:
            mutate(data)
        self.path.write_text(json.dumps(data))
        return audit.summarize(self.path)

    def test_valid_numeric_gates_do_not_approve(self):
        result = self.review()
        self.assertFalse(result["errors"])
        self.assertTrue(all(x["budgetPassed"] and x["silhouettePassed"] for x in result["lods"]))
        self.assertFalse(result["photorealApproved"])
        self.assertFalse(result["placementAllowed"])
        self.assertFalse(result["publicationAllowed"])

    def test_duplicate_lod_fails(self):
        result = self.review(lambda d: d["parts"][0]["lods"].append(
            dict(d["parts"][0]["lods"][2])))
        self.assertTrue(result["errors"])

    def test_missing_lod_fails(self):
        result = self.review(lambda d: d["parts"][0]["lods"].pop())
        self.assertTrue(result["errors"])

    def test_over_budget_fails_even_with_true_flag(self):
        result = self.review(lambda d: d["parts"][0]["lods"][2].update(triangles=1501))
        self.assertFalse(result["lods"][2]["budgetPassed"])

    def test_low_front_ratio_fails_even_with_true_flag(self):
        result = self.review(lambda d: d["parts"][0]["lods"][1]["silhouetteCoverageRatio"].update(front=0.54))
        self.assertFalse(result["lods"][1]["silhouettePassed"])

    def test_high_rear_ratio_fails_even_with_true_flag(self):
        result = self.review(lambda d: d["parts"][0]["lods"][1]["silhouetteCoverageRatio"].update(rear=1.46))
        self.assertFalse(result["lods"][1]["silhouettePassed"])

    def test_missing_ratio_fails(self):
        result = self.review(lambda d: d["parts"][0]["lods"][1].pop("silhouetteCoverageRatio"))
        self.assertFalse(result["lods"][1]["silhouettePassed"])

    def test_incomplete_report_fails(self):
        result = self.review(lambda d: d.update(completed=False))
        self.assertFalse(result["completed"])

if __name__ == "__main__":
    unittest.main()
