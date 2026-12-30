"""Fixture-level independent response test on existing effective V10 mannequin."""
import os,unittest
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from anatomical_precision_v4 import front_z
from nose_brow_formative_v10 import triangle_check
from portrait_nose_brows_v11 import REGISTRY,fields,traces
FIXTURE=os.environ.get("V11_BROW_NOSE_GLB","out/v10/parent/v10_final.glb")

@unittest.skipUnless(Path(FIXTURE).is_file(),"set V11_BROW_NOSE_GLB")
class TestV11BrowNose(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=Model(FIXTURE)
        cls.t=m.t
        cls.old={n:effective(m,n) for n in ("ContinuousBody","Eyebrow_L","Eyebrow_R")}

    def test_all_individual_signed_endpoints(self):
        for k,r in REGISTRY.items():
            for value in (r["minimum"],r["minimum"]*.5,r["maximum"]*.5,r["maximum"]):
                with self.subTest(key=k,value=value):
                    ds=fields(self.old,self.t,{k:value})
                    self.assertTrue(ds)
                    for n,d in ds.items():
                        self.assertTrue(np.isfinite(d).all())
                        self.assertEqual(d.shape,self.old[n].shape)
                        c=triangle_check(self.old[n],self.old[n]+d,self.t[n])
                        self.assertEqual(c["flips"],0)
                        self.assertGreaterEqual(c["minimum_area_ratio"],.32)
                    if k.startswith("nose."):
                        np.testing.assert_array_equal(ds["ContinuousBody"][:,2],0.)
                    else:
                        n="Eyebrow_"+k.split(".")[1]
                        self.assertEqual(set(ds),{n})
                        old=self.old[n].reshape(-1,5,4,3)[:,0].mean(1)
                        new=(self.old[n]+ds[n]).reshape(-1,5,4,3)[:,0].mean(1)
                        b=self.old["ContinuousBody"];t=self.t["ContinuousBody"]
                        off0=old[:,2]-front_z(b,t,old[:,:2])
                        off1=new[:,2]-front_z(b,t,new[:,:2])
                        np.testing.assert_allclose(off0,off1,atol=1e-10)

    def test_zero_identity(self):
        self.assertEqual(fields(self.old,self.t,{}),{})
        self.assertEqual(fields(self.old,self.t,{k:0. for k in REGISTRY}),{})

    def test_trace(self):
        out=traces(self.old,self.t)
        self.assertTrue(all(v.shape==(3,) and np.isfinite(v).all() for v in out.values()))
        for side,sign in (("L",1),("R",-1)):
            self.assertLess(sign*out[f"brow.{side}.inner"][0],sign*out[f"brow.{side}.outer"][0])
            self.assertTrue(.004<sign*out[f"nose.{side}.nostril"][0]<.0115)

if __name__=="__main__":unittest.main()
