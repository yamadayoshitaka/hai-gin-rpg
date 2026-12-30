"""Actual neutral GLB formative geometry tests (no portrait fitting)."""
import os
import unittest
from pathlib import Path
import numpy as np

from local_mannequin_v5 import Model
from anatomical_precision_v4 import aperture
from nose_brow_formative_v10 import REGISTRY, geometry, profile_values, native_vermilion

SOURCE=os.environ.get("V10_NEUTRAL_GLB","out/v9/neutral_v8_editable.glb")

@unittest.skipUnless(Path(SOURCE).is_file(),"Set V10_NEUTRAL_GLB to protected V9 neutral editable GLB")
class NeutralFormation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=Model(SOURCE)

    def test_every_shape_axis_endpoints_and_midpoint(self):
        for key in REGISTRY:
            if key.startswith("material."):continue
            for val in (0.,.5,1.):
                with self.subTest(key=key,value=val):
                    p=profile_values({key:val})
                    old,new,checks,_=geometry(self.m,p)
                    self.assertTrue(all(r["flips"]==0 and r["minimum_area_ratio"]>=.32 for r in checks.values()))
                    if val==0:
                        for name in new:np.testing.assert_array_equal(new[name],old[name])
                    else:
                        self.assertTrue(any(np.any(new[name]!=old[name]) for name in new))

    def test_combined_maximum(self):
        _,_,checks,_=geometry(self.m,profile_values({k:1. for k in REGISTRY}))
        self.assertTrue(all(r["flips"]==0 and r["minimum_area_ratio"]>=.32 for r in checks.values()))

    def test_nose_does_not_change_eye_apertures(self):
        old,new,_,_=geometry(self.m,profile_values(None))
        for s in ("L","R"):
            n="Eyeball_"+s
            t=self.m.t["ContinuousBody"];et=self.m.t[n]
            vals=[aperture(a["ContinuousBody"],t,a[n],et) for a in (old,new)]
            for a,b in zip(*vals):np.testing.assert_array_equal(a,b)

    def test_brow_root_attachment(self):
        _,_,_,brows=geometry(self.m,profile_values(None))
        self.assertEqual(sum(r["strands"] for r in brows.values()),470)
        for s,r in brows.items():
            self.assertLess(r["root_attachment_error_mm"],.001)
            self.assertGreater(r["min_nonroot_center_clearance_mm"],.05)

    def test_material_lip_bound_to_actual_groove(self):
        old,new,_,_=geometry(self.m,profile_values(None))
        mask,r=native_vermilion(new["ContinuousBody"],self.m.t["ContinuousBody"])
        self.assertTrue(np.isfinite(mask).all())
        self.assertGreater(np.max(mask),.8)
        self.assertGreater(r["median_valley_depth_mm"],.35)
        self.assertTrue(all(1494.5<y<1502.5 for y in r["groove_y_mm"]))

if __name__=="__main__":unittest.main()
