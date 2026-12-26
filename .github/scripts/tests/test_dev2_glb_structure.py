"""Pure-Python regression tests for the Blender quality script's GLB metadata gate."""
import ast
import json
import struct
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "dev2_universal_quality.py"
tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "glb_structure")
module = ast.Module(body=[function], type_ignores=[])
namespace = {"Path": Path, "struct": struct, "json": json}
exec(compile(ast.fix_missing_locations(module), str(SOURCE), "exec"), namespace)
glb_structure = namespace["glb_structure"]


def make_glb(path, payload):
    chunk = json.dumps(payload).encode("utf-8")
    chunk += b" " * ((-len(chunk)) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(chunk)) +
                     struct.pack("<I4s", len(chunk), b"JSON") + chunk)


class GLBStructureTests(unittest.TestCase):
    def test_rig_animation_and_morph_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.glb"
            make_glb(path, {
                "meshes": [{"primitives": [{"targets": [{}, {}]}]}],
                "skins": [{"joints": [0, 1, 2]}],
                "animations": [{"channels": [{"target": {"node": 0, "path": "rotation"}}, {"target": {"node": 1, "path": "translation"}}]}],
                "materials": [{}]})
            self.assertEqual(glb_structure(path), {
                "meshes": 1, "skins": 1, "animations": 1, "materials": 1,
                "jointCounts": [3], "animationChannelCounts": [2],
                "morphTargetCounts": [2], "animationTargets": [[("rotation", True), ("translation", True)]], "skinJointTotals": 3})

    def test_animation_target_path_and_missing_node(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "targets.glb"
            make_glb(path, {"animations": [{"channels": [
                {"target": {"path": "weights"}},
                {"target": {"node": 4, "path": "scale"}}]}]})
            self.assertEqual(glb_structure(path)["animationTargets"],
                             [[("scale", True), ("weights", False)]])

    def test_empty_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.glb"
            make_glb(path, {"asset": {"version": "2.0"}})
            result = glb_structure(path)
            self.assertEqual(result["jointCounts"], [])
            self.assertEqual(result["animations"], 0)

    def test_reject_oversized_json_chunk(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oversized.glb"
            make_glb(path, {})
            with path.open("r+b") as handle:
                handle.seek(12)
                handle.write(struct.pack("<I", 100000))
            with self.assertRaisesRegex(ValueError, "GLB_JSON_CHUNK_LENGTH_INVALID"):
                glb_structure(path)

    def test_reject_json_array_root(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "array.glb"
            make_glb(path, [])
            with self.assertRaisesRegex(ValueError, "GLB_JSON_ROOT_INVALID"):
                glb_structure(path)

    def test_reject_corrupt_length(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.glb"
            make_glb(path, {})
            with path.open("r+b") as handle:
                handle.seek(8)
                handle.write(struct.pack("<I", 999))
            with self.assertRaisesRegex(ValueError, "INVALID_GLB_HEADER"):
                glb_structure(path)


if __name__ == "__main__":
    unittest.main()
