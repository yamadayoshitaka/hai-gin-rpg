import unittest
from facial_micro_parts import regions,validate
from hair_parts import slots

class MicroPartsTests(unittest.TestCase):
    def test_topology(self):
        self.assertGreaterEqual(validate()["count"],70)
    def test_independent_pairs(self):
        names={x.id for x in regions()}
        for n in ("eyeball","upper_eyelid","lower_eyelid","eyebrow_inner","eyebrow_middle","eyebrow_outer",
                  "ear_helix","ear_lobe","ear_concha","ear_canal","nostril","nasal_wing","iris","pupil"):
            self.assertIn(n+".L",names)
            self.assertIn(n+".R",names)
    def test_mouth_interior(self):
        names={x.id for x in regions()}
        for n in ("upper_lip","lower_lip","oral_opening","upper_teeth","lower_teeth","upper_gum",
                  "lower_gum","tongue_root","tongue_body","tongue_tip","palate","uvula","throat"):
            self.assertIn(n,names)
    def test_hair_region_granularity(self):
        names={x.id for x in slots()}
        self.assertGreaterEqual(len(names),50)
        for n in ("fringe_center","fringe_inner.L","fringe_inner.R","face_framing_long.L",
                  "face_framing_long.R","back_center_lower","ponytail_tip","bun_core","braid_tip"):
            self.assertIn(n,names)
if __name__=="__main__":unittest.main()
