"""Offline tests for real-GLB morph support audit; no CI dispatch."""
import unittest
from unittest.mock import patch
import numpy as np
import audit_control_independence as mod


def fixture():
    names = ["eye_L__MIN", "eye_L__MAX", "nose__MIN", "nose__MAX"]
    doc = {
        "extras": {"v4_numeric_schema": {"controls": {
            "eye_L": {"type": "morph", "nodes": ["Face"], "targets": names[:2]},
            "nose": {"type": "morph", "nodes": ["Face"], "targets": names[2:]},
            "iris_L": {"type": "iris_texture"},
        }}},
        "nodes": [{"name": "Face", "mesh": 0}],
        "meshes": [{"extras": {"targetNames": names},
                    "primitives": [{"targets": [{"POSITION": i} for i in range(4)]}]}],
    }
    return doc


class IndependenceAuditTests(unittest.TestCase):
    def test_disjoint_controls_are_reported_without_approval(self):
        doc = fixture()
        values = {
            0: [[1, 0, 0], [0, 0, 0], [0, 0, 0]],
            1: [[-1, 0, 0], [0, 0, 0], [0, 0, 0]],
            2: [[0, 0, 0], [0, 1, 0], [0, 0, 0]],
            3: [[0, 0, 0], [0, -1, 0], [0, 0, 0]],
        }
        with patch.object(mod, "glb", return_value=(doc, b"")), patch.object(
            mod, "read", side_effect=lambda d, b, i: np.asarray(values[i], dtype=float)
        ):
            report = mod.audit("test.glb")
        self.assertTrue(report["pass_structural"])
        self.assertEqual(report["morph_controls"], 2)
        self.assertEqual(report["overlap_pairs"], 0)\n        self.assertEqual(report["per_control_changed_vertices"]["eye_L"]["Face"], 1)\n        self.assertEqual(report["per_control_changed_vertices"]["nose"]["Face"], 1)
        self.assertFalse(report["independence_approved"])

    def test_shared_vertices_are_not_automatically_approved(self):
        doc = fixture()
        values = {
            0: [[1, 0, 0], [0, 0, 0]],
            1: [[-1, 0, 0], [0, 0, 0]],
            2: [[0, 1, 0], [0, 0, 0]],
            3: [[0, -1, 0], [0, 0, 0]],
        }
        with patch.object(mod, "glb", return_value=(doc, b"")), patch.object(
            mod, "read", side_effect=lambda d, b, i: np.asarray(values[i], dtype=float)
        ):
            report = mod.audit("test.glb")
        self.assertEqual(report["overlap_pairs"], 1)
        self.assertEqual(report["overlaps"][0]["shared_vertices"], 1)
        self.assertFalse(report["independence_approved"])

    def test_missing_target_fails_closed(self):
        doc = fixture()
        doc["meshes"][0]["extras"]["targetNames"].remove("nose__MAX")
        with patch.object(mod, "glb", return_value=(doc, b"")), patch.object(
            mod, "read", return_value=np.asarray([[1, 0, 0]], dtype=float)
        ):
            report = mod.audit("test.glb")
        self.assertFalse(report["pass_structural"])
        self.assertTrue(any("missing/duplicate" in x for x in report["errors"]))


if __name__ == "__main__":
    unittest.main()
