"""Private GitHub Actions job. No source images or generated models enter DEV2."""
import base64, hashlib, json, os, re, struct, sys, time
from pathlib import Path

REPO='yamadayoshitaka/hai-gin-rpg-model-jobs'
COMMON='SILVER_REIGN_V10_editable_common.glb'
SHA='9ff052dcbf97991eb4df15d7a56a21efcd9a7272bf8c915df36495429de39b9c'
SIZE=170223864
SCHEMA='sr-model-job-v1'
KEY=re.compile(r'^[0-9a-f]{32}$')
HEX=re.compile(r'^[0-9a-f]{40}$')
SHA256=re.compile(r'^[0-9a-f]{64}$')
PARTS={'eye_L','eye_R','iris_L','iris_R','pupil_L','pupil_R','forehead'}
MAX=16*1024*1024
CHUNK=1024*1024
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def meta(release,job):
    m=json.loads(release['body'])
    if m.get('schema')!=SCHEMA or not KEY.fullmatch(job) or m.get('job_id')!=job or release['tag_name']!='sr-model-'+job:
        raise ValueError('Invalid job identity')
    return m
def check_job(r,j):
    m=meta(r,j)
    if (not r['draft'] or m.get('state')!='queued' or m.get('registered') is not False or
        m.get('rounds_cap')!=5 or m.get('max_candidates')!=100 or m.get('authorization')!='import-start-new-frame' or
        m.get('source_sha256')!=SHA or not HEX.fullmatch(m.get('input_blob','')) or not SHA256.fullmatch(m.get('reference_sha256',''))):
        raise ValueError('Already started or not authorized')
    return m
class GitHub:
    def __init__(self,token):
        import requests
        self.s=requests.Session()
        self.s.headers.update({'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    def request(self,method,path,**kw):
        r=self.s.request(method,'https://api.github.com/repos/'+REPO+path,timeout=(15,120),allow_redirects=False,**kw)
        if not 200<=r.status_code<300:raise RuntimeError('GitHub API '+str(r.status_code))
        return r.json() if r.status_code!=204 else None
    def get(self,path):return self.request('GET',path)
    def patch(self,i,m):return self.request('PATCH','/releases/'+str(i),json={'body':json.dumps(m,ensure_ascii=False,separators=(',',':'))})
    def ensure_private(self):
        q=self.get('')
        if q.get('full_name')!=REPO or q.get('private') is not True or q.get('visibility')!='private':raise RuntimeError('Private repository required')
    def common(self,p):
        r=self.get('/releases/tags/sr-common-v10')
        a=next((a for a in r['assets'] if a['name']==COMMON and a['state']=='uploaded' and a['size']==SIZE),None)
        if not a:raise RuntimeError('Common GLB missing')
        # requests drops auth across hosts; only initial API request carries token.
        with self.s.get('https://api.github.com/repos/'+REPO+'/releases/assets/'+str(a['id']),headers={'Accept':'application/octet-stream'},stream=True,timeout=(15,180),allow_redirects=True) as resp:
            resp.raise_for_status();n=0
            with p.open('wb') as f:
                for b in resp.iter_content(CHUNK):
                    n+=len(b)
                    if n>SIZE:raise ValueError('Common GLB length')
                    f.write(b)
        if n!=SIZE or sha(p)!=SHA:raise ValueError('Common GLB digest')
    def blob(self,s):
        b=self.get('/git/blobs/'+s)
        if b['sha']!=s or b['encoding']!='base64':raise ValueError('Input blob invalid')
        return base64.b64decode(b['content'])
    def upload(self,i,p,name):
        with p.open('rb') as f:
            r=self.s.post('https://uploads.github.com/repos/'+REPO+'/releases/'+str(i)+'/assets',params={'name':name},data=f,headers={'Content-Type':'application/octet-stream'},timeout=(15,240),allow_redirects=False)
        if not 200<=r.status_code<300:raise RuntimeError('Release upload '+str(r.status_code))
        a=r.json()
        if a['name']!=name or a['state']!='uploaded' or a['size']!=p.stat().st_size:raise RuntimeError('Release asset invalid')
        if a.get('digest') and a['digest']!='sha256:'+sha(p):raise RuntimeError('Release asset digest mismatch')
    def review_chunks(self,p,job):
        size=p.stat().st_size
        if not 12<=size<=100*CHUNK:raise ValueError('Review GLB exceeds mobile display limit')
        chunks=[];tree=[]
        with p.open('rb') as f:
            head=f.read(12)
            if head[:4]!=b'glTF' or struct.unpack('<II',head[4:])!=(2,size):raise ValueError('Invalid GLB')
            f.seek(0)
            while b:=f.read(CHUNK):
                q=self.request('POST','/git/blobs',json={'encoding':'base64','content':base64.b64encode(b).decode()})
                if not HEX.fullmatch(q['sha']):raise ValueError('Chunk sha')
                chunks.append({'sha':q['sha'],'size':len(b)})
                tree.append({'path':'chunk-%04d.bin'%len(chunks),'mode':'100644','type':'blob','sha':q['sha']})
        t=self.request('POST','/git/trees',json={'tree':tree})
        c=self.request('POST','/git/commits',json={'message':'Private GLB chunks '+job,'tree':t['sha'],'parents':[]})
        ref='refs/heads/model-data/'+job
        self.request('POST','/git/refs',json={'ref':ref,'sha':c['sha']})
        return {'size':size,'sha256':sha(p),'chunks':chunks,'ref':ref}

def execute(api,job,rid,root,engine,store_cls=None):
    api.ensure_private()
    m=check_job(api.get('/releases/'+str(rid)),job)
    running={**m,'state':'running','run_id':os.getenv('GITHUB_RUN_ID','local-test')}
    api.patch(rid,running)
    d=None
    try:
        root.mkdir(parents=True,exist_ok=True)
        p=root/COMMON;api.common(p)
        payload=api.blob(m['input_blob'])
        if not 1<=len(payload)<=MAX or hashlib.sha256(payload).hexdigest()!=m['reference_sha256']:raise ValueError('Input image digest')
        if store_cls is None:
            sys.path.insert(0,str(engine))
            from portrait_viewer_server import Store
            store_cls=Store
        store=store_cls(p,root/'jobs',render=False)
        info=store.create(payload);d=store.job(info['id'])
        trace=info['trace'];polys=trace.get('polygons',{})
        if set(polys)!=PARTS:raise ValueError('Automatic contours incomplete')
        # Existing engine, with provenance explicitly auto-estimated.
        store.start(info['id'],{'rounds':5,'approve_new_frame':True,'polygons':polys,'contour_source':'automatic'})
        while True:
            st=store.poll(info['id'])
            if st['state']!='running':break
            time.sleep(3)
        if st['state']!='completed':raise RuntimeError('Fit or physical verification failed')
        receipt=st['receipt']
        if (receipt.get('source_sha256')!=SHA or receipt.get('reference_sha256')!=m['reference_sha256'] or
            receipt.get('quality_approved') is not False or not 1<=receipt.get('rounds_used',0)<=5 or
            any(not 1<=x<=100 for x in receipt.get('candidate_counts',[])) or
            not receipt.get('final_geometry_audit',{}).get('new_contact_pass') or not receipt['final_geometry_audit'].get('oral_pass')):
            raise ValueError('Verification receipt invalid')
        if sha(d/'review.glb')!=receipt['glb_sha256'] or sha(d/'editable.glb')!=receipt['editable_sha256']:raise ValueError('GLB receipt digest')
        for n in ['review.glb','editable.glb','receipt.json','history.json','trace.json','target.json','approval.json','projection.png']:
            api.upload(rid,d/n,n)
        review=api.review_chunks(d/'review.glb',job)
        final={**running,'state':'completed','registered':False,'quality_approved':False,'review':review,
            'metrics':receipt['metrics'],'rounds_used':receipt['rounds_used'],'trace_method':'automatic unreviewed visible contours','scope':receipt['scope']}
        final.pop('input_blob',None)
        api.patch(rid,final)
    except Exception:
        if d:
            h=d/'fit/history.json'
            if h.is_file():
                try:api.upload(rid,h,'partial-history.json')
                except Exception:pass
        fail={**running,'state':'failed','error':'自動採寸または形成・物理検査・保存に失敗しました。再起動は行いません。'}
        fail.pop('input_blob',None)
        try:api.patch(rid,fail)
        except Exception:pass
        raise RuntimeError('Private model job failed (no automatic retry)') from None

def main():
    job=os.environ['MODEL_JOB_ID'];rid=int(os.environ['MODEL_RELEASE_ID'])
    if os.getenv('GITHUB_REPOSITORY')!=REPO or not KEY.fullmatch(job) or rid<=0:raise SystemExit('Invalid job context')
    api=GitHub(os.environ['GH_TOKEN']);root=Path(os.environ['RUNNER_TEMP'])/'sr-model-job'
    execute(api,job,rid,root,Path(os.environ['GITHUB_WORKSPACE'])/'engine/dev2-modules/characters/mannequin/v4')
if __name__=='__main__':main()
