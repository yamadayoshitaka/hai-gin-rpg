import unittest
from body_parameters import profile

class BodyParametersTests(unittest.TestCase):
 def test_defaults(self):
  for sex in ("female","male"):
   p=profile(sex)
   self.assertEqual(p["height_scale"],1.0)
   self.assertEqual(p["soft_tissue_scale"],1.0)
   self.assertFalse(p["quality_approved"])
 def test_height_and_mass_change_shape(self):
  short=profile("female",155,65)
  tall=profile("female",190,65)
  self.assertLess(short["height_scale"],tall["height_scale"])
  self.assertGreater(short["soft_tissue_scale"],tall["soft_tissue_scale"])
  self.assertGreater(profile("female",170,90)["soft_tissue_scale"],profile("female",170,50)["soft_tissue_scale"])
 def test_build_types(self):
  self.assertLess(profile("male",build_type="slim")["shoulder_scale"],profile("male",build_type="muscular")["shoulder_scale"])
 def test_invalid_values(self):
  for args in ({"height_cm":0},{"mass_kg":200},{"height_cm":float("nan")},{"build_type":"unknown"}):
   with self.assertRaises(ValueError):profile("female",**args)
if __name__=="__main__":unittest.main()
