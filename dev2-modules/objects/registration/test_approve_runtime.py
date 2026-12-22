import copy
import hashlib
import struct
import tempfile
from pathlib import Path
import unittest
from approve_batch import apply

GLB_FIXTURE=struct.pack("<4sII",b"glTF",2,24)+struct.pack("<I4s",4,b"JSON")+b"{}  "
RID="a"*64
def fixture():
    return {"items":[{"id":"CHAIR_001","kind":"ASSY","status":"candidate","candidateModel":"generated/CHAIR_001/candidate.glb","activeRevision":None,"candidateRevision":RID,"revisionHistory":{RID:{"kind":"ASSY","integrityReady":True,"verification":"passed","rightsMetadataReady":True,"missing":[]}}}]}
def request(path):
    return [{"objectId":"CHAIR_001","revisionId":RID,"expectedActiveRevision":None,"decision":"approve","evidence":"manual review","activeModel":path,"activeModelSha256":hashlib.sha256(GLB_FIXTURE).hexdigest()}]
def make_assets(root):
    path=Path(root)/"generated/CHAIR_001/approved.glb"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(GLB_FIXTURE)

class ApprovalRuntimeTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=self.temp.name
        make_assets(self.root)
    def test_explicit_approved_model(self):
        result=apply(fixture(),request("generated/CHAIR_001/approved.glb"),"reviewer",self.root)
        row=result["items"][0]
        self.assertEqual(row["status"],"approved")
        self.assertEqual(row["activeRevision"],RID)
        self.assertEqual(row["activeModel"],"generated/CHAIR_001/approved.glb")
    def test_candidate_path_cannot_be_approved(self):
        for path in ("generated/CHAIR_001/candidate.glb","generated/../bad.glb","https://bad.invalid/file.glb",None):
            with self.subTest(path=path):
                with self.assertRaises(ValueError): apply(fixture(),request(path),"reviewer",self.root)
    def test_batch_failure_does_not_mutate_input(self):
        registry=fixture()
        before=copy.deepcopy(registry)
        requests=request("generated/CHAIR_001/approved.glb")
        requests.append({**requests[0],"objectId":"UNKNOWN"})
        with self.assertRaises(KeyError): apply(registry,requests,"reviewer",self.root)
        self.assertEqual(registry,before)
    def test_verified_file_digest_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"generated/CHAIR_001/approved.glb"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"GLB-test-fixture")
            req=request("generated/CHAIR_001/approved.glb")
            req[0]["activeModelSha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
            row=apply(fixture(),req,"reviewer",tmp)["items"][0]
            self.assertEqual(row["activeModelSha256"],req[0]["activeModelSha256"])
            req[0]["activeModelSha256"]="0"*64
            with self.assertRaises(ValueError): apply(fixture(),req,"reviewer",tmp)
            path.unlink()
            with self.assertRaises(FileNotFoundError): apply(fixture(),req,"reviewer",tmp)
    def test_rejects_non_glb_even_with_matching_digest(self):
        path=Path(self.root)/"generated/CHAIR_001/approved.glb"
        path.write_bytes(b"not a glb but hash matches")
        req=request("generated/CHAIR_001/approved.glb")
        req[0]["activeModelSha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaises(ValueError): apply(fixture(),req,"reviewer",self.root)
    def test_missing_evidence_rejected(self):
        req=request("generated/CHAIR_001/approved.glb")
        req[0]["evidence"]=""
        with self.assertRaises(ValueError): apply(fixture(),req,"reviewer",self.root)
if __name__=="__main__": unittest.main()
