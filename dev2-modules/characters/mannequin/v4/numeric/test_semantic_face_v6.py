import unittest
import numpy as np
from semantic_face_v6 import face_field,hair_layout,hair_delta,check

class SemanticFaceTests(unittest.TestCase):
 def test_anchors_and_continuity(self):
  v=np.array([[0,1.46,.10],[0,1.46,-.04],[.11,1.46,.1],[0,1.58,.1]])
  d=face_field(v,{'chin_lift_m':.01})
  np.testing.assert_allclose(d[:,1],[.01,0,0,0],atol=1e-10)
  q=np.array([[0,1.485-.000001,.1],[0,1.485+.000001,.1]])
  self.assertLess(np.linalg.norm(np.diff(face_field(q,{'chin_lift_m':.01,'lower_jaw_lift_m':.004}),axis=0)),1e-5)
 def test_hair_root_pivot(self):
  a=np.zeros((2,27,7,3))
  for j in range(27):
   a[:,j,:,1]=-j*.003
   a[:,j,:,0]=np.cos(np.arange(7)*2*np.pi/7)*.0003+np.arange(2)[:,None]*.02
   a[:,j,:,2]=np.sin(np.arange(7)*2*np.pi/7)*.0003
  v=a.reshape(-1,3);t=np.array([[0,1,7],[189,190,196]])
  d=hair_delta(v,'L',{'fringe_L_sweep_m':.005},t)
  np.testing.assert_allclose(d.reshape(a.shape)[:,0].mean(1),0,atol=1e-10)
  self.assertGreater(abs(d).max(),.001)
  with self.assertRaises(ValueError):hair_layout(v,np.array([[0,1,189]]))
 def test_reject_reversed(self):
  v=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
  with self.assertRaises(ValueError):check('bad',v,v[[0,2,1]],np.array([[0,1,2]]))
if __name__=='__main__':unittest.main()
