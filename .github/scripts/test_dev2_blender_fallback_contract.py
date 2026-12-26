"""Static regression for Blender sibling-module resolution and fail-closed LOD.

This test runs without Blender and intentionally does not certify rendered quality.
"""
from pathlib import Path
import ast
import unittest


ROOT=Path(__file__).resolve().parent
GENERATOR=ROOT / "dev2_vegetation_spatial_lod.py"
SELECTOR=ROOT / "dev2_spatial_island_selector.py"


class BlenderFallbackContractTests(unittest.TestCase):
    def test_helper_is_a_sibling_of_generator(self):
        self.assertTrue(SELECTOR.is_file())
        self.assertEqual(SELECTOR.parent, GENERATOR.parent)

    def test_explicit_path_import_in_fallback(self):
        source=GENERATOR.read_text(encoding="utf-8")
        tree=ast.parse(source)
        funcs={node.name:node for node in tree.body if isinstance(node,ast.FunctionDef)}
        self.assertIn("trim_foliage_spatially",funcs)
        body=ast.get_source_segment(source,funcs["trim_foliage_spatially"])
        self.assertIn('with_name("dev2_spatial_island_selector.py")',body)
        self.assertIn("spec_from_file_location",body)
        self.assertIn("SPATIAL_SELECTOR_MISSING",body)
        self.assertIn("SPATIAL_SELECTOR_IMPORT_FAILED",body)
        self.assertIn('selection["sourceCells"]',body)
        self.assertNotIn("from dev2_spatial_island_selector import",body)

    def test_fallback_only_on_known_budget_failures(self):
        source=GENERATOR.read_text(encoding="utf-8")
        self.assertIn('"CLUSTER_GLOBAL_BUDGET_UNMET:"',source)
        self.assertIn('"CLUSTER_BUDGET_INFEASIBLE:"',source)
        self.assertIn("trim_foliage_spatially(leaves,actual_leaf_budget,span)",source)
        self.assertIn("CANOPY_3D_OCCUPANCY_REGRESSION",source)
        self.assertIn("CANOPY_PRESERVATION_BUDGET_CONFLICT",source)


if __name__=="__main__":
    unittest.main()
