import dataclasses, math, unittest
from collections import Counter
from quad_cage_v3 import Params,build,audit,subdivide
class TestV3(unittest.TestCase):
    def test_topology_and_variants(self):
        base=build()
        for p in [Params(),Params(height=1.55,build=-.25,leg=.9),Params(height=1.9,build=.6,hip=.85,shoulder=1.15),Params(nose=1.15,jaw=.85,mouth_width=1.1),Params(arm=1.1,hand=1.1,foot=.9),Params(head_width=1.1,ear_size=.9)]:
            c=build(p);r=audit(c)
            self.assertEqual(c.f,base.f);self.assertEqual(c.region,base.region)
            self.assertEqual((r["components"],r["nonmanifold_edges"],r["euler"]),(1,0,2))
            self.assertTrue(all(math.isfinite(t) for v in c.v for t in v))
            self.assertTrue(all(len(set(f))==4 for f in c.f))
            self.assertEqual([x[0] for x in c.bones],[x[0] for x in base.bones])
    def test_subdivision_correspondence(self):
        c=build();v,f=subdivide(c.v,c.f);p=build(Params(nose=1.1))
        vv,ff=subdivide(p.v,p.f);self.assertEqual(f,ff);self.assertEqual(len(v),len(vv))
        self.assertEqual(len(f),4*len(c.f));self.assertNotEqual(v,vv)
    def test_bad_inputs(self):
        for p in [Params(height=10),Params(eye_size=0),Params(build=2),Params(nose=float("nan"))]:
            with self.assertRaises(ValueError):build(p)
if __name__=="__main__":unittest.main()
