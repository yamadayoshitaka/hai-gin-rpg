"""No GitHub calls / real image regression. Worker contract tests."""
import hashlib,json,struct,tempfile,unittest
from pathlib import Path
from model_job import *
JOB='1'*32;BLOB='2'*40;PAYLOAD=b'synthetic test fixture'
def release():
    return {'id':5,'tag_name':'sr-model-'+JOB,'draft':True,'body':json.dumps({'schema':SCHEMA,'job_id':JOB,'state':'queued','registered':False,
        'rounds_cap':5,'max_candidates':100,'authorization':'import-start-new-frame','source_sha256':SHA,'input_blob':BLOB,
        'reference_sha256':hashlib.sha256(PAYLOAD).hexdigest()})}
class FakeApi:
    def __init__(self):self.r=release();self.uploaded=[];self.states=[]
    def ensure_private(self):pass
    def get(self,path):assert path=='/releases/5';return self.r
    def patch(self,i,m):assert i==5;self.states.append(m['state']);self.r['body']=json.dumps(m)
    def common(self,p):p.write_bytes(b'fake source')
    def blob(self,s):assert s==BLOB;return PAYLOAD
    def upload(self,i,p,name):assert i==5 and p.is_file();self.uploaded.append(name)
    def review_chunks(self,p,job):assert job==JOB;return {'size':p.stat().st_size,'sha256':sha(p),'chunks':[{'sha':BLOB,'size':p.stat().st_size}]}
class FakeStore:
    complete=True
    def __init__(self,p,root,render):self.d=root/'test';self.d.mkdir(parents=True)
    def create(self,b):assert b==PAYLOAD;return {'id':'test','trace':{'polygons':{p:[] for p in PARTS} if self.complete else {}}}
    def job(self,i):return self.d
    def start(self,i,v):
        assert v['rounds']==5 and v['approve_new_frame'] and v['contour_source']=='automatic'
        for n in ('review.glb','editable.glb'):(self.d/n).write_bytes(b'glTF'+struct.pack('<II',2,12))
        for n in ('receipt.json','history.json','trace.json','target.json','approval.json','projection.png'):(self.d/n).write_bytes(b'fixture')
    def poll(self,i):
        return {'state':'completed','receipt':{'source_sha256':SHA,'reference_sha256':hashlib.sha256(PAYLOAD).hexdigest(),
            'quality_approved':False,'rounds_used':1,'candidate_counts':[96],'final_geometry_audit':{'new_contact_pass':True,'oral_pass':True},
            'glb_sha256':sha(self.d/'review.glb'),'editable_sha256':sha(self.d/'editable.glb'),'metrics':{'all_7_mean':.8},'scope':'test'}}
class Missing(FakeStore):complete=False
class Test(unittest.TestCase):
    def test_job_completed_and_duplicate_rejected(self):
        a=FakeApi()
        with tempfile.TemporaryDirectory() as t:
            execute(a,JOB,5,Path(t),Path(t),FakeStore)
            self.assertEqual(a.states,['running','completed']);self.assertEqual(len(a.uploaded),8)
            m=meta(a.r,JOB);self.assertNotIn('input_blob',m);self.assertFalse(m['quality_approved'])
            with self.assertRaises(ValueError):execute(a,JOB,5,Path(t),Path(t),FakeStore)
    def test_incomplete_automatic_trace_no_glb(self):
        a=FakeApi()
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(RuntimeError):execute(a,JOB,5,Path(t),Path(t),Missing)
            self.assertEqual(a.states,['running','failed']);self.assertEqual(a.uploaded,[])
    def test_invalid_cap_or_job_never_starts(self):
        a=FakeApi();m=meta(a.r,JOB);m['rounds_cap']=6;a.r['body']=json.dumps(m)
        with self.assertRaises(ValueError):check_job(a.r,JOB)
        with self.assertRaises(ValueError):check_job(release(),'3'*32)
    def test_real_chunk_order_and_glb_header(self):
        class ChunkAPI:
            def __init__(self):self.writes=[]
            def request(self,method,path,**kw):
                self.writes.append((path,kw['json']))
                if path=='/git/blobs':return {'sha':hashlib.sha1(base64.b64decode(kw['json']['content'])).hexdigest()}
                return {'sha':'a'*40}
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'test.glb';n=CHUNK+40;p.write_bytes(b'glTF'+struct.pack('<II',2,n)+b'\x00'*(n-12))
            a=ChunkAPI();ret=GitHub.review_chunks(a,p,JOB)
            self.assertEqual([x['size'] for x in ret['chunks']],[CHUNK,40])
            self.assertEqual(ret['sha256'],sha(p));self.assertEqual(a.writes[-1][1]['ref'],'refs/heads/model-data/'+JOB)
if __name__=='__main__':unittest.main()
