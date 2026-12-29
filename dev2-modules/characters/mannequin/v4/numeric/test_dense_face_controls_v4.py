import unittest
import numpy as np
from dense_face_controls_v4 import cardinal, compact, append_sparse_delta
from audit_anatomy_glb_v4 import read

class DenseControlsTests(unittest.TestCase):
    def test_exact_cardinal_isolation(self):
        k=np.array([0.,.18,.39,.61,.82,1.])
        a=np.stack([cardinal(k,k,i) for i in range(len(k))])
        np.testing.assert_allclose(a,np.eye(len(k)))
    def test_partition_at_midpoints(self):
        k=np.array([0.,.15,.3,.65,1.])
        u=np.linspace(0,1,200)
        self.assertTrue(np.allclose(sum(cardinal(u,k,i) for i in range(len(k))),1.))
    def test_compact_support(self):
        np.testing.assert_allclose(compact(np.array([-2.,-1.,0.,1.,2.])),[0,0,1,0,0])
    def test_sparse_exact(self):
        d={"bufferViews":[],"accessors":[]};buf=bytearray();m={"primitives":[{}]}
        delta=np.zeros((24,3),np.float32);delta[2,1]=.12345;delta[20,0]=-.002
        append_sparse_delta(d,buf,m,"test",delta)
        self.assertEqual(d["accessors"][0]["sparse"]["count"],2)
        np.testing.assert_array_equal(read(d,buf,0),delta)
if __name__=="__main__":unittest.main()
