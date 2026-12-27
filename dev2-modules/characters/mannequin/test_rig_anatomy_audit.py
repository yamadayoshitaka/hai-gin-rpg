import unittest
from action_rig_adapter import adapt_action
from rig_joint_limits import bone_joint
from rig_anatomy_audit import REQUIRED
class RigAuditContractTests(unittest.TestCase):
 def test_required_bones_cover_retarget_walk(self):
  required=set(REQUIRED)
  for sex in ("female_default","male_default"):
   sample=adapt_action("walk",0.25,sex)
   self.assertTrue(set(sample["rig_pose_deg"]).issubset(required))
 def test_required_bones_have_anatomical_labels(self):
  self.assertEqual(bone_joint("upper_arm.L"),"shoulder")
  self.assertEqual(bone_joint("thigh.R"),"hip")
  self.assertIn("pelvis",REQUIRED)
 def test_nonzero_forearm_twist_not_silently_accepted(self):
  from action_rig_adapter import map_pose_to_rig
  self.assertEqual(map_pose_to_rig({"forearm.R":(0,0,30)})["unsupported_nonzero_joints"],["forearm.R"])
if __name__=="__main__":unittest.main()
