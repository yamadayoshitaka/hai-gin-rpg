import unittest
from precise_face_features import propose, compare

class SupplementalTests(unittest.TestCase):
    def test_observed_only_and_bounded(self):
        actual={s:{"brow_height":.15,"brow_width":.50,"brow_arch":.07,"brow_thickness":.04,
                   "brow_horizontal":.0,"iris_radius":.10,"iris_x":0.,"iris_z":0.} for s in "RL"}
        ref={s:dict(a) for s,a in actual.items()}
        ref["R"]["brow_height"]=.36;ref["L"]["iris_radius"]=.15
        defs={"brow_R_height":{"min":-1,"max":1},"iris_scale_L":{"min":.8,"max":1.2},
              "ear_R_height":{"min":-1,"max":1}}
        self.assertEqual(propose(ref,actual,defs),{"brow_R_height":1.,"iris_scale_L":1.2})
        self.assertGreater(compare(ref,actual)["mean_error_ipd"],0)
        self.assertEqual(compare(actual,actual)["mean_error_ipd"],0)
if __name__=="__main__":unittest.main()
