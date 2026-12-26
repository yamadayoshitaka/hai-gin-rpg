import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).with_name("dev2_spatial_island_selector.py")
spec = importlib.util.spec_from_file_location("selector", p)
selector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selector)


class SpatialIslandSelectorTests(unittest.TestCase):
    def test_distributed_cells_and_hard_budget(self):
        items = [((0,0,0), 3), ((0,0,0), 3),
                 ((1,0,0), 3), ((1,0,0), 3),
                 ((2,0,0), 3), ((2,0,0), 3)]
        result = selector.select_spatial_islands(items, 9)
        self.assertEqual(result["triangles"], 9)
        self.assertEqual(result["cellsRepresented"], 3)
        self.assertEqual(result["indices"], [0, 2, 4])

    def test_deterministic(self):
        items = [((i % 4, i % 3, 0), (i % 5)+1) for i in range(100)]
        a = selector.select_spatial_islands(items, 75)
        self.assertEqual(a, selector.select_spatial_islands(items, 75))
        self.assertLessEqual(a["triangles"], 75)

    def test_preserves_original_index_mapping_with_unsorted_costs(self):
        items = [((0,0,0), 9), ((0,0,0), 2), ((1,0,0), 3),
                 ((1,0,0), 8), ((2,0,0), 4)]
        result = selector.select_spatial_islands(items, 9)
        self.assertEqual(result["indices"], [1, 2, 4])
        self.assertEqual(result["triangles"], 9)
        self.assertEqual(result["cellsRepresented"], 3)

    def test_does_not_split_an_island_to_meet_budget(self):
        items = [((0,0,0), 5), ((1,0,0), 6)]
        result = selector.select_spatial_islands(items, 10)
        self.assertEqual(result["indices"], [0])
        self.assertEqual(result["triangles"], 5)

    def test_fails_closed_when_every_island_exceeds_budget(self):
        items = [((0,0,0), 50), ((1,0,0), 60)]
        with self.assertRaisesRegex(ValueError, "NO_FEASIBLE"):
            selector.select_spatial_islands(items, 10)

    def test_rejects_impossible_budget(self):
        with self.assertRaisesRegex(ValueError, "NO_FEASIBLE"):
            selector.select_spatial_islands([((0,0,0), 5)], 4)

    def test_rejects_bad_input(self):
        for items, budget in [([], 5), ([((0,0,0), 0)], 5),
                              ([((0,0,0), 2)], 0)]:
            with self.subTest(items=items, budget=budget):
                with self.assertRaises(ValueError):
                    selector.select_spatial_islands(items, budget)


if __name__ == "__main__":
    unittest.main()
