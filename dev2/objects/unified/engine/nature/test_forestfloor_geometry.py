"""Geometry regressions independent of Blender and external photo download."""
import hashlib
import math
import unittest
from forestfloor_geometry import generate_leaf_litter,generate_twig_litter

def terrain(x,y):
    return .03*math.sin(x*.8+y*.25)

class ForestFloorGeometry(unittest.TestCase):
    def test_near_mid_far_budgets_and_determinism(self):
        for count in (0,190,1200):
            a=generate_leaf_litter(count,20261226,terrain)
            self.assertEqual(a,generate_leaf_litter(count,20261226,terrain))
            verts,faces,uvs=a
            self.assertEqual(len(verts),count*21)
            self.assertEqual(len(faces),count*24)
            self.assertEqual(len(uvs),len(verts))
            self.assertTrue(all(all(math.isfinite(v) for v in p) for p in verts))
            self.assertTrue(all(-4.0<=p[0]<=4.0 and -4.0<=p[1]<=4.0 for p in verts))
            self.assertTrue(all(all(0<=u<=1 for u in uv) for uv in uvs))
            self.assertTrue(all(len(set(triangle))==3 and max(triangle)<len(verts) for triangle in faces))
    def test_leaf_has_lift_and_curve(self):
        verts,faces,uvs=generate_leaf_litter(1,7,terrain)
        heights=[verts[j*3+1][2]-terrain(*verts[j*3+1][:2]) for j in range(7)]
        self.assertGreater(heights[3],heights[0]+.002)
        self.assertGreater(heights[3],heights[-1]+.002)
        self.assertGreater(len(set(round(verts[i][2],4) for i in range(21))),3)
    def test_verified_photo_region_selector(self):
        seen=[]
        def brown_pixel(u,v):
            seen.append((u,v))
            return u>=.45
        verts,faces,uvs=generate_leaf_litter(24,11,terrain,brown_pixel)
        self.assertGreaterEqual(len(seen),24)
        self.assertEqual(len(verts),24*21)
        self.assertEqual(len(faces),24*24)
        self.assertTrue(all(0<=u<=1 and 0<=v<=1 for u,v in uvs))
    def test_twig_budget_and_origin(self):
        verts,faces,uvs=generate_twig_litter(100,88,terrain)
        self.assertEqual(len(verts),1500)
        self.assertEqual(len(faces),2000)
        self.assertEqual(len(uvs),len(verts))
        self.assertTrue(all(max(f)<len(verts) for f in faces))
        self.assertTrue(all(-4<=p[0]<=4 and -4<=p[1]<=4 for p in verts))
    def test_invalid_counts_are_fail_closed(self):
        for count in (-1,1801,True,1.2):
            with self.assertRaises(ValueError):
                generate_leaf_litter(count,1,terrain)
        for count in (-1,131,False,2.2):
            with self.assertRaises(ValueError):
                generate_twig_litter(count,1,terrain)

if __name__=="__main__":
    unittest.main()
