import unittest
from unittest.mock import patch
import front_fit_gate as gate
class GateTests(unittest.TestCase):
    @patch.object(gate,"detect")
    @patch.object(gate,"compare")
    def test_all_regions_must_pass(self,compare,detect):
        compare.return_value={"groups":{"eyes":.01,"nose":.02,"mouth":.06,"contour":.01},"landmark_mean":.02}
        r=gate.evaluate("a","b")
        self.assertFalse(r["approved"])
        self.assertAlmostEqual(r["score"],.94)
    @patch.object(gate,"detect")
    @patch.object(gate,"compare")
    def test_exact_threshold(self,compare,detect):
        compare.return_value={"groups":dict.fromkeys(gate.REQUIRED,.05),"landmark_mean":.05}
        self.assertTrue(gate.evaluate("a","b")["approved"])
    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):gate.evaluate("a","b",1.2)
if __name__=="__main__":unittest.main()
