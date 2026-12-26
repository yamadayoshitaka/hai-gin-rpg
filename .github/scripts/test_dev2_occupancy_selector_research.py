import unittest
from dev2_occupancy_selector_research import select_coverage_islands


class CoverageResearchTests(unittest.TestCase):
    def test_prefers_coverage_over_redundant_cheap_islands(self):
        islands=[(1,[(0,0,0)]),(1,[(0,0,0)]),
                 (2,[(1,0,0),(2,0,0)]),(2,[(3,0,0),(4,0,0)])]
        result=select_coverage_islands(islands,4,min_coverage=.8)
        self.assertEqual(result["indices"],[2,3])
        self.assertEqual(result["coverageRatio"],.8)

    def test_fails_closed_when_coverage_unaffordable(self):
        with self.assertRaisesRegex(RuntimeError,"CANOPY_COVERAGE_BUDGET_INFEASIBLE"):
            select_coverage_islands([(2,[(0,0,0)]),(2,[(1,0,0)])],2,min_coverage=1)

    def test_deterministic_tie_breaking(self):
        islands=[(1,[(0,0,0)]),(1,[(1,0,0)])]
        self.assertEqual(select_coverage_islands(islands,1,min_coverage=.5)["indices"],[0])

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            select_coverage_islands([(1,[(0,0,0)])],0)


if __name__=="__main__":
    unittest.main()
