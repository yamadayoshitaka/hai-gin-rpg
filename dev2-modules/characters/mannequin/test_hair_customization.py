import unittest
from hair_customization import compile_style

class HairCustomizationTests(unittest.TestCase):
    def test_independent_left_right(self):
        x=compile_style("long",{"face_framing_long.L":{"length":0.7,"color":"#FF0000"},
                                "face_framing_long.R":{"length":0.2,"color":"#0000FF"}})
        self.assertEqual(x["slots"]["face_framing_long.L"]["length"],0.7)
        self.assertEqual(x["slots"]["face_framing_long.R"]["length"],0.2)
        self.assertEqual(x["slots"]["face_framing_long.L"]["color"],"#ff0000")
        self.assertEqual(x["slots"]["face_framing_long.R"]["color"],"#0000ff")
    def test_bald(self):
        self.assertEqual(compile_style("bald")["slots"],{})
        with self.assertRaises(ValueError):compile_style("bald",{"fringe_center":{"length":0.1}})
    def test_invalid(self):
        for overrides in ({"missing":{"length":0.2}},
                          {"fringe_center":{"length":-1}},
                          {"fringe_center":{"color":"red"}},
                          {"fringe_center":{"strand_count":1.5}}):
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):compile_style("long",overrides)
    def test_default_not_mutated(self):
        x=compile_style("short",{"fringe_center":{"length":0.8}})
        y=compile_style("short")
        self.assertNotEqual(x["slots"]["fringe_center"]["length"],y["slots"]["fringe_center"]["length"])

if __name__=="__main__":unittest.main()
