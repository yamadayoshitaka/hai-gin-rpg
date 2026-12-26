import json
import tempfile
import unittest
from pathlib import Path
from run_candidate_batch import execute


class CandidateBatchTest(unittest.TestCase):
    def test_failure_isolation_and_actual_counts(self):
        attempted = []
        def run(key):
            attempted.append(key)
            if key == "rock":
                raise RuntimeError("source timeout")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "report.json"
            result = execute(["rock", "road"], run, p)
            self.assertEqual(attempted, ["rock", "road"])
            self.assertEqual(result["state"], "BUILD_PARTIAL_FAILURE")
            self.assertEqual(result["generatedCandidateCount"], 1)
            self.assertEqual(result["visualApprovedCount"], 0)
            self.assertEqual(result, json.loads(p.read_text()))
