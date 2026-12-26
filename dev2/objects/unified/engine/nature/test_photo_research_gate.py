"""Research revision budget regression checks; never generate or approve art here."""
import json,tempfile,unittest
from pathlib import Path
from photo_research_gate import validate,assert_can_generate,LEDGER

class ResearchGateTests(unittest.TestCase):
    def test_four_real_visual_rejections_and_one_remaining_pass(self):
        data=validate()
        self.assertEqual(len(data["attempts"]),4)
        self.assertFalse(data["approved"])
        self.assertFalse(data["placementAllowed"])
        with self.assertRaisesRegex(RuntimeError,"REQUIRES_VERIFIED_INDIVIDUAL_LEAF_PHOTO_ALPHA"):
            assert_can_generate("forestfloor",1)
        with self.assertRaisesRegex(RuntimeError,"FIVE_REVISION_LIMIT"):
            assert_can_generate("forestfloor",2)
    def test_fifth_rejection_locks_future(self):
        data=validate()
        new={**data["attempts"][-1],"revision":5,"workflowRun":999999999,"artifactId":777777,"glbNearSha256":"a"*64,"cyclesNearSha256":"b"*64,"cyclesDetailSha256":"c"*64}
        data["attempts"].append(new)
        data["fifthSourceReady"]=True
        data["fifthSourceEvidence"]={"license":"CC0-1.0","alphaSha256":"d"*64}
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"history.json"
            path.write_text(json.dumps(data))
            self.assertEqual(len(validate(path)["attempts"]),5)
            with self.assertRaises(RuntimeError):assert_can_generate("forestfloor",1,path)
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
