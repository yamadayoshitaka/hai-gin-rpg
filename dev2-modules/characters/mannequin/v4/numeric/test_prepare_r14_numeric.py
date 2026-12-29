"""Offline transactional R14 registration tests (no Blender, no CI)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import prepare_r14_numeric as mod

class Tests(unittest.TestCase):
    def setup_files(self, folder):
        source = folder / "source.glb"
        schema = folder / "schema.json"
        output = folder / "output.glb"
        report = folder / "report.json"
        source.write_bytes(b"source")
        schema.write_text(json.dumps({"cage_eye_L_upper_curve": {}}))
        doc = {"extras": {"v4_numeric_schema": {"controls": {
            "cage_eye_L_upper_curve": {
                "nodes": ["ContinuousBody"], "targets": ["cage_eye_L_upper_curve__MIN",
                                                          "cage_eye_L_upper_curve__MAX"]}}}},
            "nodes": [{"name": "ContinuousBody", "mesh": 0}],
            "meshes": [{"extras": {"targetNames": ["cage_eye_L_upper_curve__MIN",
                                                  "cage_eye_L_upper_curve__MAX"]},
                        "primitives": [{"targets": [{"POSITION": 0}, {"POSITION": 1}]}]}]}
        return source, schema, output, report, doc

    def test_publish_only_after_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, schema, output, report, doc = self.setup_files(Path(tmp))
            def register(src, sch, candidate):
                candidate.write_bytes(b"registered")
                return 1
            with patch.object(mod, "convert", side_effect=register), \
                 patch.object(mod, "glb", return_value=(doc, b"binary")), \
                 patch.object(mod, "read", return_value=np.zeros((3, 3))):
                evidence = mod.run(source, schema, output, report)
            self.assertEqual(output.read_bytes(), b"registered")
            self.assertEqual(evidence["validated_mesh_target_pairs"], 2)
            self.assertFalse(evidence["quality_approved"])
            self.assertTrue(report.exists())

    def test_rejects_nonfinite_without_publishing(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, schema, output, report, doc = self.setup_files(Path(tmp))
            def register(src, sch, candidate):
                candidate.write_bytes(b"bad")
                return 1
            with patch.object(mod, "convert", side_effect=register), \
                 patch.object(mod, "glb", return_value=(doc, b"binary")), \
                 patch.object(mod, "read", return_value=np.array([[float("nan"), 0, 0]])):
                with self.assertRaisesRegex(ValueError, "Nonfinite real GLB"):
                    mod.run(source, schema, output, report)
            self.assertFalse(output.exists())
            self.assertFalse(report.exists())

if __name__ == "__main__":
    unittest.main()
