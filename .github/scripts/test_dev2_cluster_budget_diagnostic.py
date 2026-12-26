"""Static regression checks for the Blender-only cluster budget diagnostic.

Extract only the pure function via AST; do not import bpy or execute the generator.
"""
import ast
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("dev2_vegetation_spatial_lod.py")
tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == "clustered_foliage_budget_diagnostic"]
if len(functions) != 1:
    raise AssertionError("Expected exactly one cluster diagnostic function")
namespace = {}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(SCRIPT), "exec"), namespace)
diagnose = namespace["clustered_foliage_budget_diagnostic"]


class ClusterBudgetDiagnosticTests(unittest.TestCase):
    def test_empty_canopy(self):
        report = diagnose([], 4000)
        self.assertTrue(report["anyMinimumFeasible"])
        self.assertTrue(report["feasible"])
        self.assertEqual(report["levels"][0]["minimumTriangles"], 0)

    def test_budget_too_small(self):
        report = diagnose([], 1)
        self.assertFalse(report["feasible"])
        self.assertFalse(report["anyMinimumFeasible"])
        self.assertEqual(report["levels"], [])

    def test_coarsening_reduces_cluster_floor(self):
        foliage = [{"cell": (x, 0, 0), "cost": 10} for x in range(10)]
        report = diagnose(foliage, 4)
        self.assertFalse(report["levels"][0]["minimumFeasible"])
        self.assertTrue(report["levels"][-1]["minimumFeasible"])
        self.assertTrue(report["anyMinimumFeasible"])

    def test_infeasible_even_after_coarsening(self):
        foliage = [{"cell": (x * 64, 0, 0), "cost": 10} for x in range(10)]
        report = diagnose(foliage, 4)
        self.assertFalse(report["anyMinimumFeasible"])

    def test_tiny_mesh_decimate_guard_present(self):
        """Regression: do not repeatedly invoke COLLAPSE on <=3 triangles."""
        decimators = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                      and node.name == "decimate"]
        self.assertEqual(len(decimators), 1)
        guards = [node for node in ast.walk(decimators[0])
                  if isinstance(node, ast.If)
                  and isinstance(node.test, ast.Compare)
                  and isinstance(node.test.left, ast.Name)
                  and node.test.left.id == "actual"
                  and any(isinstance(op, ast.LtE) for op in node.test.ops)
                  and any(isinstance(value, ast.Constant) and value.value == 3
                          for value in node.test.comparators)]
        self.assertTrue(guards, "Expected tiny-mesh early-return guard")

    def test_no_mutation(self):
        foliage = [{"cell": (0, 1, 2), "cost": 8}]
        original = [dict(part) for part in foliage]
        diagnose(foliage, 12)
        self.assertEqual(foliage, original)


if __name__ == "__main__":
    unittest.main()
