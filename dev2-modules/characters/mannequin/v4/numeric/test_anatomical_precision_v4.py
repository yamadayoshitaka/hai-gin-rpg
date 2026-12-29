import unittest
import numpy as np
from anatomical_precision_v4 import front_z, reframe, lid_field, area_guard

class PrecisionTests(unittest.TestCase):
    def test_front_ray_does_not_fill_hole(self):
        v=np.array([[0.,0.,1.],[1.,0.,1.],[0.,1.,1.],[0.,0.,2.],[1.,0.,2.],[0.,1.,2.]])
        t=np.array([[0,1,2],[3,4,5]])
        q=front_z(v,t,np.array([[.25,.25],[.9,.9]]))
        self.assertAlmostEqual(q[0],2.);self.assertTrue(np.isneginf(q[1]))
    def test_strand_transport_preserves_ring_radius(self):
        center=np.array([[[0.,0.,0.],[0.,0.,1.],[0.,0.,2.]]])
        offsets=np.array([[.1,0,0],[0,.1,0],[-.1,0,0],[0,-.1,0]])
        v=center[:,:,None]+offsets
        new=center.copy();new[:,:,0]=[0.,.5,1.]
        q=reframe(v,new)
        self.assertTrue(np.allclose(q.mean(2),new))
        self.assertTrue(np.allclose(np.linalg.norm(q-new[:,:,None],axis=-1),.1))
    def test_lid_field_is_side_local_and_away_from_brow(self):
        x=np.linspace(.015,.045,20);lo=np.full(20,1.560);hi=np.full(20,1.568)
        v=np.array([[.030,1.568,.131],[-.03,1.568,.131],[.03,1.585,.131],[.03,1.568,.10]])
        d=lid_field(v,(x,lo,hi),"L","upper_arch")
        self.assertGreater(d[0,1],.001)
        self.assertTrue(np.allclose(d[1:],0))
    def test_triangle_guard_exposes_actual_reversal(self):
        v=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        q=v.copy();q[2,1]=-1
        self.assertEqual(area_guard(np.array([[0,1,2]]),v,q)[1],1)
if __name__=="__main__":unittest.main()
