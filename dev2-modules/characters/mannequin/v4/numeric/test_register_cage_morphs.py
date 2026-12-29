"""Offline unit tests for cage morph registration; no Blender or GitHub Actions."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import register_cage_morphs as mod

def fixture():
    names = ["cage_eye_L_upper_curve__MIN", "cage_eye_L_upper_curve__MAX"]
    doc = {
        "extras": {"v4_numeric_schema": {"version": "keep", "controls": {"existing": {"type": "iris_texture"}}}},
        "nodes": [{"name": "ContinuousBody", "mesh": 0}],
        "meshes": [{"extras": {"targetNames": names},
                    "primitives": [{"attributes": {"POSITION": 0},
                                    "targets": [{"POSITION": 1}, {"POSITION": 2}]}]}],
        "accessors": [{"count": 3, "type": "VEC3"} for _ in range(3)],
    }
    schema = {"cage_eye_L_upper_curve": {"targets": names, "node": "ContinuousBody",
                                         "min": -.3, "max": .3, "baseline": 0}}
    return doc, schema

class CageRegistrationTests(unittest.TestCase):
    def test_preserves_schema_and_registers_actual_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, schema, output = (Path(tmp)/x for x in ("source.glb", "schema.json", "output.glb"))
            source.write_bytes(b"placeholder")
            doc, specs = fixture()
            schema.write_text(json.dumps(specs))
            saved = {}
            def capture(d, b, path):
                saved.update(d)
                Path(path).write_bytes(b"registered")
            with patch.object(mod, "glb", return_value=(doc, memoryview(b""))), patch.object(mod, "pack", side_effect=capture):
                self.assertEqual(mod.convert(source, schema, output), 1)
            result = saved["extras"]["v4_numeric_schema"]
            self.assertEqual(result["version"], "keep")
            self.assertIn("existing", result["controls"])
            control = result["controls"]["cage_eye_L_upper_curve"]
            self.assertEqual(control["nodes"], ["ContinuousBody"])
            self.assertEqual(control["targets"], specs["cage_eye_L_upper_curve"]["targets"])
            self.assertEqual((control["min"], control["max"], control["default"]), (-1, 1, 0))
    def test_eye_lashes_are_registered_as_same_numeric_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, schema, output = (Path(tmp)/x for x in ("source.glb", "schema.json", "output.glb"))
            source.write_bytes(b"placeholder")
            doc, specs = fixture()
            doc["nodes"].append({"name": "Lashes_upper_L", "mesh": 1})
            doc["meshes"].append(json.loads(json.dumps(doc["meshes"][0])))
            specs["cage_eye_L_upper_curve"].pop("node")
            specs["cage_eye_L_upper_curve"]["nodes"] = ["ContinuousBody", "Lashes_upper_L"]
            schema.write_text(json.dumps(specs))
            saved = {}
            with patch.object(mod, "glb", return_value=(doc, memoryview(b""))), patch.object(mod, "pack", side_effect=lambda d,b,p: saved.update(d)):
                self.assertEqual(mod.convert(source, schema, output), 1)
            nodes = saved["extras"]["v4_numeric_schema"]["controls"]["cage_eye_L_upper_curve"]["nodes"]
            self.assertEqual(nodes, ["ContinuousBody", "Lashes_upper_L"])
    def test_rejects_missing_target_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, schema, output = (Path(tmp)/x for x in ("source.glb", "schema.json", "output.glb"))
            source.write_bytes(b"placeholder")
            doc, specs = fixture()
            doc["meshes"][0]["extras"]["targetNames"].pop()
            schema.write_text(json.dumps(specs))
            with patch.object(mod, "glb", return_value=(doc, memoryview(b""))):
                with self.assertRaisesRegex(ValueError, "Missing cage target"):
                    mod.convert(source, schema, output)
            self.assertFalse(output.exists())
    def test_rejects_overwriting_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"same.glb"
            source.write_bytes(b"placeholder")
            with self.assertRaisesRegex(ValueError, "preserved"):
                mod.convert(source, source, source)

if __name__ == "__main__":
    unittest.main()
