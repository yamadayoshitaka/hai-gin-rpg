import unittest
from anatomy_pattern_batch import make_variant,PROFILES,FACE_PROFILES,PRESETS

class PatternTests(unittest.TestCase):
    def test_all_combinations(self):
        ids=set()
        for body in PROFILES:
            for face in FACE_PROFILES:
                for hair in PRESETS:
                    ir=make_variant(body,face,hair)
                    self.assertNotIn(ir["pattern_id"],ids)
                    ids.add(ir["pattern_id"])
                    self.assertFalse(ir["image_recognition_completed"])
                    self.assertFalse(ir["geometry_generated"])
                    self.assertEqual(ir["approval"],"unapproved")
        self.assertEqual(len(ids),288)
    def test_independent_side_parts(self):
        ir=make_variant("neutral_female","wide_eyes","long")
        names={x["id"] for x in ir["parts"]}
        self.assertIn("eye.L",names)
        self.assertIn("eye.R",names)
        self.assertIn("hair.face_framing_long.L",names)
        self.assertIn("hair.face_framing_long.R",names)
    def test_body_and_face_profiles_change_shape(self):
        a=make_variant("neutral_female","neutral","short")
        b=make_variant("stocky","wide_jaw","short")
        def part(ir,name):return next(x for x in ir["parts"] if x["id"]==name)
        self.assertNotEqual(part(a,"ribcage")["scale"],part(b,"ribcage")["scale"])
        self.assertNotEqual(part(a,"jaw")["scale"],part(b,"jaw")["scale"])
    def test_invalid(self):
        with self.assertRaises(ValueError):make_variant("unknown","neutral","short")
if __name__=="__main__":unittest.main()
