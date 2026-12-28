import unittest,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from hairline_v4 import observe, compare, candidate_proposals, bounded_fit, HAIRLINE

class HairlineTests(unittest.TestCase):
    def setUp(self):
        self.points={"left_eye_inner":[174,180],"left_eye_outer":[134,180],"right_eye_inner":[226,180],"right_eye_outer":[266,180]}
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
    def image(self, name, fringe=False, dy=0, bald=False):
        x,y=np.meshgrid(np.arange(400),np.arange(360))
        # Neutral background, coherent visible head, known color transition.
        a=np.zeros((360,400,3),dtype=np.uint8)+30
        head=((x-200)/126)**2+((y-164)/150)**2<1
        a[head]=[201,146,119]
        boundary=106+dy+4*((x-200)/60)**2
        if fringe:boundary=120+(.65*(x-200))
        if not bald:a[head & (y<boundary)]=[66,58,53]
        p=Path(self.tmp.name)/(name+".png");Image.fromarray(a).save(p);return p
    def test_visible_fit(self):
        a=observe(self.image("reference"),self.points)
        b=observe(self.image("shifted",dy=8),self.points)
        self.assertEqual(a["state"],"visible_boundary_measured",a)
        self.assertEqual(b["state"],"visible_boundary_measured",b)
        m=compare(a,b)
        self.assertGreater(m["error_ipd"],.05);self.assertLess(m["error_ipd"],.13)
        self.assertFalse(a["anatomical_hairline_verified"])
    def test_fringe_unobservable(self):
        a=observe(self.image("fringe",fringe=True),self.points)
        self.assertEqual(a["state"],"unobservable",a)
        self.assertIsNone(compare(a,a)["error_ipd"])
    def test_bald_not_hairline(self):
        a=observe(self.image("bald",bald=True),self.points)
        self.assertEqual(a["state"],"unobservable",a)
    def test_bounds_and_preserve_face(self):
        defs={k:{"type":"morph","min":-1,"max":1,"default":0} for k in HAIRLINE}
        seen=set()
        p=candidate_proposals({"mouth_width":.17,"hairline_height":1},defs,.2,seen)
        self.assertEqual(len(p),5)
        self.assertTrue(all(v["mouth_width"]==.17 for _,v in p))
        self.assertFalse(candidate_proposals({"mouth_width":.17,"hairline_height":1},defs,.2,seen))
    def test_bounded_callback(self):
        ref=observe(self.image("ref2"),self.points)
        shifted=observe(self.image("shift2",dy=8),self.points)
        defs={k:{"type":"morph","min":-1,"max":1,"default":0} for k in HAIRLINE}
        face={"score":.90,"worst_point_error":.2,"target_met":False}
        initial={"values":{"mouth_width":.17},"hairline":shifted,"face_metric":face}
        calls=[]
        def evaluate(v):
            calls.append(v)
            return {"values":v,"hairline":ref,"face_metric":face if len(calls)>1 else dict(face,score=.89)}
        best,report=bounded_fit(ref,initial,defs,evaluate,2)
        self.assertEqual(len(calls),2)
        self.assertEqual(report["candidates_used"],2)
        self.assertEqual(report["attempts"][0]["state"],"bald_face_regression_rejected")
        self.assertEqual(report["attempts"][1]["state"],"improved")
        self.assertEqual(report["metric"]["error_ipd"],0)
        self.assertEqual(best["values"]["mouth_width"],.17)
if __name__=="__main__":unittest.main()
