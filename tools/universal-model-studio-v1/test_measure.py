import unittest
from measure import combine
from part_measure import fuse_part,anchor_offset
class Measurements(unittest.TestCase):
    def test_dimensions(self):
        data={"views":{v:{"width_px":40 if v in ("front","back") else 20,"height_px":100} for v in ("front","right","back","left")}}
        self.assertEqual(combine(data,2)["dimensions_m"],{"width":.8,"depth":.4,"height":2})
        self.assertIsNone(combine(data)["dimensions_m"])
    def test_part(self):
        frames={v:[0,0,100,100] for v in ("front","right")}
        p=fuse_part("head",{"front":[30,10,70,30],"right":[40,10,60,30]},frames,2)
        self.assertAlmostEqual(p["dimensions"]["width"],.8)
        self.assertAlmostEqual(p["dimensions"]["depth"],.4)
        self.assertAlmostEqual(p["center"]["z"],1.6)
        self.assertEqual(p["status"],"candidate")
    def test_missing_depth(self):
        p=fuse_part("wall",{"front":[10,10,50,50]},{"front":[0,0,100,100]},2)
        self.assertIsNone(p["dimensions"]["depth"])
    def test_anchor(self):
        self.assertEqual(anchor_offset([1,2,3],[0,1,2]),[1,1,1])
    def test_invalid(self):
        with self.assertRaises(ValueError): fuse_part("x",{"front":[0,0,200,100]},{"front":[0,0,100,100]},2)
if __name__=="__main__":unittest.main()
