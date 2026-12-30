"""Neutral V10 effective-mesh formation tests for outline and nasal V12 basis."""
import os,unittest
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from nose_brow_formative_v10 import triangle_check
from anatomical_precision_v4 import aperture
from check_oral_r10 import inspect_meshes
from dental_surface_v4 import probe
from portrait_face_outline_v12 import REGISTRY,fields,traces

FIXTURE=os.environ.get("V12_FACE_GLB","out/v10/parent/v10_final.glb")

def generic_profile(s):
    # s=+1 narrow/pointed, s=-1 wide/round. No portrait measurements.
    p={"outline.chin.width_ratio":-.12*s,"outline.chin.height_m":.0025*s,
       "outline.chin.taper_ratio":.10*s,"outline.chin.curve_m":.0012*s,
       "nose12.ridge_taper_ratio":.10*s,"nose12.tip_width_ratio":-.08*s,
       "nose12.base_width_ratio":-.08*s,"nose12.base_y_m":.0007*s,
       "nose12.columella_width_ratio":-.06*s}
    for side in ("L","R"):
        p[f"outline.{side}.jaw_width_m"]=-.0035*s
        p[f"outline.{side}.jaw_angle_deg"]=5.*s
        p[f"outline.{side}.cheek_width_m"]=-.002*s
        p[f"nose12.{side}.ala_x_m"]=-.00065*s
        p[f"nose12.{side}.nostril_aspect_ratio"]=.07*s
    return p

@unittest.skipUnless(Path(FIXTURE).is_file(),"Set V12_FACE_GLB to the protected generic V10 effective GLB")
class FaceFormation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=Model(FIXTURE)
        cls.old={n:effective(cls.m,n) for n in cls.m.mesh}
        cls.t=cls.m.t
        cls.b=cls.old["ContinuousBody"]

    def test_individual_bounds(self):
        for k,r in REGISTRY.items():
            for w in (-1.,-.5,.5,1.):
                val=r["maximum"]*w
                with self.subTest(key=k,value=val):
                    d=fields(self.old,self.t,{k:val})
                    self.assertEqual(set(d),{"ContinuousBody"})
                    q=d["ContinuousBody"]
                    self.assertEqual(q.shape,self.b.shape)
                    self.assertTrue(np.isfinite(q).all())
                    self.assertTrue(np.any(q))
                    np.testing.assert_array_equal(q[:,2],0.)
                    # Every control leaves the lower neck and torso unchanged.
                    np.testing.assert_array_equal(q[self.b[:,1]<1.448],0.)
                    c=triangle_check(self.b,self.b+q,self.t["ContinuousBody"])
                    self.assertEqual(c["flips"],0)
                    self.assertGreaterEqual(c["minimum_area_ratio"],.32)
                    if k.startswith(("outline.L.","nose12.L.")):
                        np.testing.assert_array_equal(q[self.b[:,0]<=0],0.)
                    if k.startswith(("outline.R.","nose12.R.")):
                        np.testing.assert_array_equal(q[self.b[:,0]>=0],0.)

    def test_identity(self):
        self.assertEqual(fields(self.old,self.t,{}),{})
        self.assertEqual(fields(self.old,self.t,{k:0. for k in REGISTRY}),{})

    def test_two_independent_compounds_and_contact(self):
        ref=traces(self.old,self.t);bt=self.t["ContinuousBody"]
        for s in (1,-1):
            d=fields(self.old,self.t,generic_profile(s))["ContinuousBody"]
            new=dict(self.old);new["ContinuousBody"]=self.b+d
            c=triangle_check(self.b,new["ContinuousBody"],bt)
            self.assertEqual(c["flips"],0)
            self.assertGreaterEqual(c["minimum_area_ratio"],.32)
            cur=traces(new,self.t)
            self.assertGreater(-s*(cur["outline.L.y1495"][0]-ref["outline.L.y1495"][0]),.003)
            self.assertGreater(-s*(cur["outline.L.y1535"][0]-ref["outline.L.y1535"][0]),.0015)
            self.assertGreater(-s*(cur["outline.chin.tip"][1]-ref["outline.chin.tip"][1]),.0015)
            for side in ("L","R"):
                n="Eyeball_"+side
                a=aperture(self.b,bt,self.old[n],self.t[n])
                b=aperture(new["ContinuousBody"],bt,self.old[n],self.t[n])
                for x,y in zip(a,b):np.testing.assert_array_equal(x,y)
            def get(n):return new[n],self.t[n]
            self.assertEqual(inspect_meshes(get,self.m.mesh),{})
            exact,holes=probe(get,self.m.mesh)
            self.assertEqual(exact,{})
            self.assertEqual(holes,[])

if __name__=="__main__":unittest.main()
