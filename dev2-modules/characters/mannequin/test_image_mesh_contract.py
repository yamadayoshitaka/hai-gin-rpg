import unittest
from image_mesh_contract import create_part,export_ir,sample,Evidence

class ImageMeshContractTests(unittest.TestCase):
    def test_different_left_right(self):
        p=export_ir(sample())["parts"]
        left=next(x for x in p if x["id"]=="fringe.L")
        right=next(x for x in p if x["id"]=="fringe.R")
        self.assertNotEqual(left["curl"],right["curl"])
        self.assertNotEqual(left["scale"],right["scale"])
        self.assertNotEqual(left["color_tip"],right["color_tip"])
    def test_body_face_hair_share_contract(self):
        self.assertEqual({x["kind"] for x in sample()},{"hair","face","arm"})
    def test_occlusion_evidence(self):
        p=next(x for x in export_ir(sample())["parts"] if x["id"]=="back_hair")
        self.assertTrue(p["evidence"][0]["inferred"])
    def test_reject_invalid_color(self):
        p=create_part("x","hair","L","scalp","head",color_root="red")
        with self.assertRaises(ValueError):export_ir([p])
    def test_reject_unsupported_type(self):
        p=create_part("x","unknown","L","root","head")
        with self.assertRaises(ValueError):export_ir([p])
    def test_reject_unsafe_occlusion_confidence(self):
        p=create_part("x","face","C","head","head",evidence=[Evidence("front",confidence=.9,occluded=True)])
        with self.assertRaises(ValueError):export_ir([p])
if __name__=="__main__":unittest.main()
