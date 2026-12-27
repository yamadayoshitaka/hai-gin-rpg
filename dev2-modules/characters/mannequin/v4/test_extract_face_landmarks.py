import unittest
from extract_face_landmarks import ratios
class FaceRatios(unittest.TestCase):
 def test_normalization(self):
  pts={234:(0,0),454:(1,0),98:(.4,.2),327:(.6,.2),168:(.5,.1),2:(.5,.4),61:(.3,.7),291:(.7,.7),0:(.5,.65),13:(.5,.68),14:(.5,.71),17:(.5,.74),133:(.45,.3),362:(.55,.3),159:(.4,.27),145:(.4,.32),386:(.6,.27),374:(.6,.32),152:(.5,.99)}
  x=ratios(pts)
  self.assertAlmostEqual(x["nose_width_ratio"],.2)
  self.assertAlmostEqual(x["mouth_width_ratio"],.4)
  self.assertIsNone(x["ear_height_ratio"])
 def test_missing_landmark(self):
  with self.assertRaises(ValueError):ratios({234:(0,0),454:(1,0)})
if __name__=="__main__":unittest.main()
