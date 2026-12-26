"""Research revision budget regression checks; never generate or approve art here."""
import json,tempfile,unittest
from pathlib import Path
from photo_research_gate import validate,assert_can_generate,LEDGER

class ResearchGateTests(unittest.TestCase):
    def test_five_actual_visual_rejections_lock_generation(self):
        data=validate()
        self.assertEqual(len(data["attempts"]),5)
        self.assertEqual(data["attempts"][-1]["workflowRun"],51890799552)
        self.assertEqual(data["attempts"][-1]["result"],"rejected")
        self.assertFalse(data["approved"])
        self.assertFalse(data["placementAllowed"])
        with self.assertRaisesRegex(RuntimeError,"FIVE_REVISION_LIMIT"):
            assert_can_generate("forestfloor",1)
        with self.assertRaisesRegex(RuntimeError,"FIVE_REVISION_LIMIT"):
            assert_can_generate("forestfloor",2)
    def test_fourth_attempt_fixture_needs_true_photo_alpha_source(self):
        data=validate()
        data["attempts"]=data["attempts"][:4]
        data["fifthSourceReady"]=False
        data["fifthSourceEvidence"]=None
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"history.json"
            path.write_text(json.dumps(data))
            self.assertEqual(len(validate(path)["attempts"]),4)
            with self.assertRaisesRegex(RuntimeError,"REQUIRES_VERIFIED_INDIVIDUAL_LEAF_PHOTO_ALPHA"):
                assert_can_generate("forestfloor",1,path)
            with self.assertRaisesRegex(RuntimeError,"FIVE_REVISION_LIMIT"):
                assert_can_generate("forestfloor",2,path)
    def test_reject_approval_and_duplicate_run(self):
        original=validate()
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"history.json"
            for name in ("approved","duplicateRun"):
                data=json.loads(json.dumps(original))
                if name=="approved":data["approved"]=True
                else:data["attempts"][1]["workflowRun"]=data["attempts"][0]["workflowRun"]
                p.write_text(json.dumps(data))
                with self.assertRaises(AssertionError):validate(p)

if __name__=="__main__":unittest.main()
