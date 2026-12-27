import unittest
from rig_joint_limits import bone_joint,expected_constraint_count
from joint_combat_contract import LIMITS
class RigJointLimitsTests(unittest.TestCase):
 def test_existing_bone_names(self):
  for name,joint in {"upper_arm.L":"shoulder","forearm.R":"elbow","hand.L":"wrist","thigh.R":"hip","shin.L":"knee","foot.R":"ankle","toe.L":"toe","neck":"neck","spine":"spine"}.items():
   self.assertEqual(bone_joint(name),joint)
 def test_unmapped_bones_remain_free(self):
  self.assertIsNone(bone_joint("root"))
  self.assertIsNone(bone_joint("finger1.L"))
 def test_limits_valid(self):
  names=["root","neck","spine","upper_arm.L","upper_arm.R","shin.L","toe.R","finger1.L"]
  self.assertEqual(expected_constraint_count(names),6)
  for joint in ("shoulder","elbow","hip","knee","ankle"):
   self.assertEqual(len(LIMITS[joint]),3)
   self.assertTrue(all(lo<=hi for lo,hi in LIMITS[joint]))
if __name__=="__main__":unittest.main()
