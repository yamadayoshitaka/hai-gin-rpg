import unittest
import numpy as np
from types import SimpleNamespace
from local_mannequin_v5 import kernel,farthest,candidate_ids,part_field,validate_value
class LocalTests(unittest.TestCase):
    def test_kernel_boundaries(self):
        np.testing.assert_allclose(kernel(np.array([0,1,2.])),[1,0,0])
    def test_unique_sampling(self):
        v=np.array([[0.,0,0],[1,0,0],[2,0,0],[3,0,0]])
        self.assertEqual(len(np.unique(farthest(v,4),axis=0)),4)
    def test_insufficient_samples(self):
        with self.assertRaises(ValueError):farthest(np.zeros((2,3)),3)
    def test_projection_registry(self):
        d={"local_shape_controls":{"x":{"group":"g","observable":"front_xy_candidate"},"z":{"group":"g","observable":"depth_requires_multiview"}},"part_controls":{"r":{"part":"g","observable":"projected_candidate","verified":True},"bad":{"part":"g","observable":"projected_candidate","verified":False}}}
        self.assertEqual(set(candidate_ids(d)),{"x","z","r"})
        self.assertEqual(set(candidate_ids(d,front_only=True)),{"x","r"})
    def test_rigid_transform(self):
        m=SimpleNamespace(v={"p":np.array([[1.,0,0],[0,1,0]])})
        p={"mesh":"p","pivot":[0.,0,0],"kind":"rigid_part"}
        s={x:np.zeros(3) for x in ("translate","rotate","scale","pivot")};s["rotate"][2]=90
        np.testing.assert_allclose(m.v["p"]+part_field(m,p,s),[[0,1,0],[-1,0,0]],atol=1e-12)
    def test_reject_invalid(self):
        for x in (float("nan"),True,2):
            with self.assertRaises(ValueError):validate_value("x",x,-1,1)
    def test_pivot_only_no_geometry(self):
        m=SimpleNamespace(v={"p":np.array([[1.,0,0],[0,1,0]])});p={"mesh":"p","pivot":[0.,0,0],"kind":"rigid_part"}
        s={x:np.zeros(3) for x in ("translate","rotate","scale","pivot")};s["pivot"][1]=2
        np.testing.assert_allclose(part_field(m,p,s),0)
if __name__=="__main__":unittest.main()
