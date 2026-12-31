"""Real local API and V13 batch smoke test using only synthetic projected geometry."""
import argparse,sys,time,json,threading,urllib.request,urllib.error,io,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--web-root',required=True);ap.add_argument('--work',required=True);ap.add_argument('--module-dir',default=str(Path(__file__).resolve().parent));args=ap.parse_args()
module=Path(args.module_dir).resolve();sys.path.insert(0,str(module));sys.path.insert(0,str(module/'numeric'))
from portrait_viewer_server import Store,server
from portrait_projection_v11 import Projector
from portrait_profile_v13_guarded import Geometry,registry
from portrait_live_target import polygon_points
from portrait_measure_v13 import KEYS
work=Path(args.work).resolve();work.mkdir(parents=True,exist_ok=True)
src=Path(args.source).resolve()
p=Projector(src,768);geo=Geometry(src)
# Generic synthetic target, a bounded local perturbation of the neutral model.
reg=registry();profile={'eye13:v13_eye_L_upper_k04':.0005,'eye13:v13_eye_R_upper_k04':-.0005}
d=geo.fields(profile);verts={**geo.old,**{n:geo.old[n]+v for n,v in d.items()}}
buf=p.raster(verts);masks={}
for s in 'RL':
    masks['eye_'+s]=p.eye_mask(buf,s);masks['iris_'+s]=p.iris_mask(buf,s)&masks['eye_'+s];masks['pupil_'+s]=p.pupil_mask(buf,s)&masks['eye_'+s]
roi=np.zeros((768,768),bool);roi[175:340,200:570]=True;masks['forehead']=p.forehead_mask(buf,roi)
def envelope(m,axis=0):
    a=m if not axis else m.T
    y,x=np.where(a);rows=np.unique(y);rows=rows[::max(1,int(np.ceil(len(rows)/90)))]
    pts=[]
    for i in rows:
        xx=np.where(a[i])[0];pts.append([xx.min()+.25,i+.5])
    for i in rows[::-1]:
        xx=np.where(a[i])[0];pts.append([xx.max()+.75,i+.5])
    q=np.array(pts);q=q[:,::-1] if axis else q
    return (q*.94+14).tolist()
poly={k:envelope(v,axis=0 if k=='forehead' else 1) for k,v in masks.items()}
for k in KEYS:polygon_points(poly[k],k)
im=np.zeros((768,768,3),np.uint8)+24
colors={'eye_R':(190,180,164),'eye_L':(190,180,164),'iris_R':(75,95,115),'iris_L':(75,95,115),'pupil_R':(15,15,18),'pupil_L':(15,15,18),'forehead':(185,142,120)}
for k,m in masks.items():im[m]=colors[k]
img=Image.new('RGB',(750,750),(24,24,24));img.paste(Image.fromarray(im).resize((722,722)),(14,14));b=io.BytesIO();img.save(b,format='PNG')
s=Store(src,work/'jobs',render=False);h=server(s,Path(args.web_root),0);threading.Thread(target=h.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(h.server_port)
def req(path,data=None,typ=None,raw=False):
    headers={'X-SR-Request':'face-viewer-v1'}
    if typ:headers['Content-Type']=typ
    with urllib.request.urlopen(urllib.request.Request(base+path,data,headers),timeout=90) as f:
        q=f.read();return q if raw else json.loads(q)
assert b'dev2-face-regression-viewer.html' in req('/dev2-menu.html',raw=True)
assert '顔'.encode() in req('/dev2-face-regression-viewer.html',raw=True)
assert req('/api/health')['max_rounds']==5
j=req('/api/jobs',b.getvalue(),'image/png');assert j['state']=='ready';jid=j['id']
print('UPLOAD',jid,'manual fallback',j['trace'].get('warning'),flush=True)
params={'rounds':1,'approve_new_frame':False,'polygons':poly}
try:req('/api/jobs/'+jid+'/start',json.dumps(params).encode(),'application/json');raise AssertionError('unapproved run allowed')
except urllib.error.HTTPError as e:assert e.code==400
params['approve_new_frame']=True
start=req('/api/jobs/'+jid+'/start',json.dumps(params).encode(),'application/json');assert start['state']=='running';print('APPROVED SYNTHETIC ONE ROUND',flush=True)
try:req('/api/jobs/'+jid+'/start',json.dumps(params).encode(),'application/json');raise AssertionError('duplicate frame allowed')
except urllib.error.HTTPError as e:assert e.code==400
for i in range(300):
    p=req('/api/jobs/'+jid)
    if i%5==0:print('POLL',i,p['state'],p.get('rounds_done'),p.get('log','')[-180:],flush=True)
    if p['state']!='running':break
    time.sleep(2)
assert p['state']=='completed',p
r=p['receipt'];data=req('/api/jobs/'+jid+'/review.glb',raw=True)
assert data[:4]==b'glTF' and hashlib.sha256(data).hexdigest()==r['glb_sha256']
assert req('/api/jobs/'+jid+'/projection.png',raw=True)[:8]==b'\x89PNG\r\n\x1a\n'
assert r['rounds_used']==1 and r['candidate_counts'][0]<=100 and r['quality_approved'] is False
assert r['review_equivalence']['passed'] and r['source_sha256']==s.sha
report={'test':'synthetic GLB-derived target; no original portrait used','result':'pass','http_upload':True,'authorization_rejected':True,'duplicate_rejected':True,'actual_glb_download_sha256':r['glb_sha256'],'source_sha256':r['source_sha256'],'receipt':r}
(work/'receipt.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print('PASS',json.dumps({'baseline':r['baseline']['all_7_mean'],'final':r['metrics']['all_7_mean'],'rounds':r['rounds_used'],'attempts':r['candidate_counts'],'size':r['review_bytes']}),flush=True)
h.shutdown()
