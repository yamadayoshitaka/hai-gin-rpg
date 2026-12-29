import unittest
import numpy as np
from complete_face_controls import scalp_width_follow
from audit_numeric_ranges import triangle_check

class RepairsTests(unittest.TestCase):
    def setUp(self):
        x,y=np.meshgrid(np.linspace(-.08,.08,10),np.linspace(1.60,1.67,8))
        self.body=np.column_stack((x.ravel(),y.ravel(),np.zeros(x.size)))
    def test_affine_width_preserves_ribbon_orientation(self):
        d=np.zeros_like(self.body);d[:,0]=.205*self.body[:,0]
        v=np.array([[.03,1.61,0.],[.0301,1.61,0.],[.031,1.62,0.]])
        follow,r=scalp_width_follow(self.body,d,v)
        self.assertAlmostEqual(r["slope"],.205)
        self.assertTrue(np.allclose(follow[:,0],.205*v[:,0]))
        self.assertTrue(triangle_check(np.array([[0,1,2]]),v,v+follow)["passed"])
    def test_nonaffine_scalp_rejected(self):
        d=np.zeros_like(self.body);d[5,2]=.004
        with self.assertRaises(ValueError):scalp_width_follow(self.body,d,self.body)
    def test_insufficient_samples_rejected(self):
        with self.assertRaises(ValueError):scalp_width_follow(self.body[:4],self.body[:4]*0,self.body)
    def test_guard_rejects_reversed(self):
        v=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        q=v.copy();q[2,1]=-1
        r=triangle_check(np.array([[0,1,2]]),v,q)
        self.assertEqual(r["reversed_triangles"],1);self.assertFalse(r["passed"])
    def test_guard_rejects_collapsed(self):
        v=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        q=v.copy();q[2,1]=.2
        self.assertFalse(triangle_check(np.array([[0,1,2]]),v,q)["passed"])

if __name__=="__main__":unittest.main()
