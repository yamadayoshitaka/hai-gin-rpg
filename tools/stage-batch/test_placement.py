import unittest
from placement import Placement,validate,transition
class StageTests(unittest.TestCase):
    def test_castle(self):
        self.assertEqual(len(validate([Placement("castle",0,0,100,100)],100,100)),10000)
    def test_bridge_rotation(self):
        p=Placement("bridge",0,0,15,9,90)
        self.assertEqual(len(validate([p],9,15)),135)
    def test_overlap(self):
        with self.assertRaises(ValueError):
            validate([Placement("a",0,0,2,2),Placement("b",1,1,1,1)],4,4)
    def test_outside(self):
        with self.assertRaises(ValueError):
            validate([Placement("castle",0,0,100,100)],58,58)
    def test_damage(self):
        self.assertEqual(transition(100,100,25)["state"],"damaged")
        self.assertEqual(transition(75,100,45)["state"],"critical")
        self.assertEqual(transition(30,100,30)["state"],"broken")
        self.assertTrue(transition(30,100,30)["refresh_collision_and_navigation"])
if __name__=="__main__": unittest.main()
