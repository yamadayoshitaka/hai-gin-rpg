import unittest
from fit_landmarks import fit
class FitTests(unittest.TestCase):
 def test_bounded(self):
  schema={"nose-width":{"group":"nose","limits":[-1,1]}}
  shape,report=fit({"nose_width_ratio":.50},schema)
  self.assertEqual(shape["nose-width"],1)
  self.assertTrue(report["observations"]["nose_width_ratio"]["clamped"])
 def test_unknown_not_invented(self):
  shape,report=fit({"nose_width_ratio":.25},{})
  self.assertEqual(shape,{})
  self.assertTrue(report["warnings"])
 def test_invalid(self):
  with self.assertRaises(ValueError):fit({"nose_width_ratio":float("nan")},{})
if __name__=="__main__":unittest.main()
