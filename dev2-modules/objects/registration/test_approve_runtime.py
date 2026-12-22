import copy
import unittest
from approve_batch import apply

RID="a"*64
def fixture():
    return {"items":[{"id":"CHAIR_001","kind":"ASSY","status":"candidate","candidateModel":"generated/CHAIR_001/candidate.glb","activeRevision":None,"candidateRevision":RID,"revisionHistory":{RID:{"kind":"ASSY","integrityReady":True,"verification":"passed","rightsMetadataReady":True,"missing":[]}}}]}
def request(path):
    return [{"objectId":"CHAIR_001","revisionId":RID,"expectedActiveRevision":None,"decision":"approve","evidence":"manual review","activeModel":path}]
class ApprovalRuntimeTest(unittest.TestCase):
    def test_explicit_approved_model(self):
        result=apply(fixture(),request("generated/CHAIR_001/approved.glb"),"reviewer")
        row=result["items"][0]
        self.assertEqual(row["status"],"approved")
        self.assertEqual(row["activeRevision"],RID)
        self.assertEqual(row["activeModel"],"generated/CHAIR_001/approved.glb")
    def test_candidate_path_cannot_be_approved(self):
        for path in ("generated/CHAIR_001/candidate.glb","generated/../bad.glb","https://bad.invalid/file.glb",None):
            with self.subTest(path=path):
                with self.assertRaises(ValueError): apply(fixture(),request(path),"reviewer")
    def test_batch_failure_does_not_mutate_input(self):
        registry=fixture()
        before=copy.deepcopy(registry)
        requests=request("generated/CHAIR_001/approved.glb")
        requests.append({**requests[0],"objectId":"UNKNOWN"})
        with self.assertRaises(KeyError): apply(registry,requests,"reviewer")
        self.assertEqual(registry,before)
    def test_missing_evidence_rejected(self):
        req=request("generated/CHAIR_001/approved.glb")
        req[0]["evidence"]=""
        with self.assertRaises(ValueError): apply(fixture(),req,"reviewer")
if __name__=="__main__": unittest.main()
