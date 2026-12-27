import unittest
from joint_combat_contract import skeleton_limits,clamp_pose,sword_sweep_hits,validate

class CombatRigTests(unittest.TestCase):
    def test_joint_limits(self):
        self.assertEqual(validate(),18)
        names={x.name for x in skeleton_limits()}
        for name in ("shoulder","elbow","forearm","wrist","hip","knee","ankle","toe"):
            self.assertIn(name+".L",names)
            self.assertIn(name+".R",names)
    def test_joint_clamp(self):
        j=next(x for x in skeleton_limits() if x.name=="elbow.L")
        self.assertEqual(clamp_pose(j,(-30,90,400)),(0,0,5))
    def test_blade_sweep_hits_between_frames(self):
        a=((0,0,0),(0,0,1))
        b=((2,0,0),(2,0,1))
        self.assertTrue(sword_sweep_hits(a,b,(1,0,.5),.1)["hit"])
        self.assertFalse(sword_sweep_hits(a,b,(1,3,.5),.1)["hit"])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            sword_sweep_hits(((0,0,0),(0,0,1)),((1,0,0),(1,0,1)),(0,0,0),-1)
if __name__=="__main__":unittest.main()
