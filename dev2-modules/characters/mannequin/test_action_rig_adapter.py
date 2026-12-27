import unittest
from action_rig_adapter import map_pose_to_rig,adapt_action
class ActionRigAdapterTests(unittest.TestCase):
 def test_mapping(self):
  result=map_pose_to_rig({"shoulder.L":(10,0,0),"elbow.L":(30,0,0),"hip.R":(20,0,0),"knee.R":(45,0,0),"neck":(5,0,0)})
  self.assertEqual(result["rig_pose_deg"]["upper_arm.L"],(10.,0.,0.))
  self.assertEqual(result["rig_pose_deg"]["forearm.L"],(30.,0.,0.))
  self.assertEqual(result["rig_pose_deg"]["shin.R"],(45.,0.,0.))
 def test_unsupported_twist_is_not_misapplied(self):
  self.assertEqual(map_pose_to_rig({"forearm.L":(0,0,30)})["unsupported_nonzero_joints"],["forearm.L"])
 def test_walk(self):
  p=adapt_action("walk",0.25,"female_default")
  self.assertIn("thigh.L",p["rig_pose_deg"])
  self.assertIn("upper_arm.R",p["rig_pose_deg"])
  self.assertFalse(p["runtime_ik_solved"])
 def test_reject_bad(self):
  for pose in ({"hip":(0,0,0)},{"unknown.L":(0,0,0)},{"hip.L":(float("nan"),0,0)}):
   with self.assertRaises(ValueError):map_pose_to_rig(pose)
if __name__=="__main__":unittest.main()
