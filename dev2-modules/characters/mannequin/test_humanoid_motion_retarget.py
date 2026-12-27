import unittest
from humanoid_motion_retarget import ACTIONS,PROFILES,JOINTS,retarget

class RetargetTests(unittest.TestCase):
    def test_every_action_every_profile(self):
        for action in ACTIONS:
            for profile in PROFILES:
                for phase in (0,.25,.5,.75,1):
                    p=retarget(action,phase,profile)
                    self.assertEqual(set(p["joint_angles_deg"]),set(JOINTS))
                    for name,angles in p["joint_angles_deg"].items():
                        joint=JOINTS[name]
                        for a,(lo,hi) in zip(angles,(joint.flexion,joint.abduction,joint.twist)):
                            self.assertLessEqual(lo,a)
                            self.assertLessEqual(a,hi)
    def test_shared_action_different_body(self):
        a=retarget("walk",.25,"female_default")
        b=retarget("walk",.25,"male_default")
        self.assertNotEqual(a["joint_angles_deg"]["hip.L"],b["joint_angles_deg"]["hip.L"])
        self.assertNotEqual(a["root_motion"],b["root_motion"])
    def test_override_clamped(self):
        p=retarget("idle",0,overrides={"elbow.R":(999,999,999)})
        self.assertEqual(p["joint_angles_deg"]["elbow.R"],(145,0,5))
    def test_bad_action(self):
        with self.assertRaises(ValueError):retarget("unknown",.25)
if __name__=="__main__":unittest.main()
