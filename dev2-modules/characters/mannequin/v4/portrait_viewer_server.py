"""Local-only DEV2 face import/fit service. No GitHub credentials or Actions.
Run from the v4 directory with an explicitly selected neutral common GLB.
"""
import argparse, hashlib, json, mimetypes, os, re, shutil, subprocess, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'numeric'))
from portrait_live_target import normalize,auto_trace,build_target
from portrait_live_measure import LiveMeasure
from portrait_live_fit import trial
from portrait_profile_v13_guarded import Geometry,guard
from portrait_fit_v12 import collision_audit,oral_guard
from compact_review_glb import compact
import numpy as np
from PIL import Image,ImageDraw

MAX_IMAGE=16*1024*1024
FILES={'reference.png','projection.png','review.glb','editable.glb','receipt.json','trace.json','target.json','approval.json','history.json','front.png'}
KEY=re.compile(r'^[a-f0-9]{32}$')
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(tmp,path)
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def final_geometry_audit(source,selected,root):
    base=Geometry(source);final=Geometry(selected)
    delta={n:final.old[n]-base.old[n] for n in base.old}
    quality=guard(base.old,base.t,delta)
    passed,contact=collision_audit(base,final.old,root,"final_cumulative")
    oral_ok,oral=oral_guard(base,final.old)
    if not passed or not oral_ok:raise ValueError("累積形状検査が不合格のため表示用GLBを公開しません。")
    return {"geometry":quality,"contact":contact,"oral":oral,"new_contact_pass":passed,"oral_pass":oral_ok}

def comparison(measure,reference,output):
    """Diagnostic: original trace + actual final depth-raster contour. No RGB likeness claim."""
    from scipy.ndimage import binary_erosion
    img=Image.open(reference).convert('RGB').resize((750,750),Image.Resampling.LANCZOS)
    a=img.copy();b=img.copy();da=ImageDraw.Draw(a);db=ImageDraw.Draw(b)
    colors={'eye_R':'#47f1ff','eye_L':'#47f1ff','iris_R':'#ffdd62','iris_L':'#ffdd62','pupil_R':'#fd89e2','pupil_L':'#fd89e2','forehead':'#69ffb4'}
    for k,p in measure.raw_poly.items():
        q=[tuple(x) for x in p];da.line(q+q[:1],fill=colors[k],width=2)
    for k,m in measure.masks().items():
        yy,xx=np.where(m&~binary_erosion(m));q=(np.c_[xx+.5,yy+.5]+measure.origin)/2@measure.A.T+measure.T
        for x,y in q:
            if 0<=x<750 and 0<=y<750:db.ellipse((x-.6,y-.6,x+.6,y+.6),fill=colors[k])
    canvas=Image.new('RGB',(1500,783),'#19232b');canvas.paste(a,(0,33));canvas.paste(b,(750,33));d=ImageDraw.Draw(canvas)
    d.text((12,9),'Reference / confirmed contours',fill='white');d.text((762,9),'Actual GLB / projected contours',fill='white');canvas.save(output)

class Store:
    def __init__(self,source,root,face_model=None,render=True):
        self.source=Path(source).resolve();self.root=Path(root).resolve();self.root.mkdir(parents=True,exist_ok=True)
        if not self.source.is_file() or self.source.suffix.lower()!='.glb':raise ValueError('Neutral common GLB required')
        self.sha=sha(self.source);self.model=face_model;self.render=render;self.lock=threading.Lock();self.active=None
        for d in self.root.iterdir():
            if KEY.fullmatch(d.name) and (d/'status.json').is_file():
                x=load(d/'status.json')
                if x['state']=='running':self.status(d,'interrupted','前回の実行が中断されました。履歴は保持されています。')
    def job(self,key):
        if not KEY.fullmatch(key):raise ValueError('Invalid job ID')
        d=self.root/key
        if not (d/'status.json').is_file():raise FileNotFoundError('Job not found')
        return d
    def status(self,d,state,message,**extra):
        write(d/'status.json',{'id':d.name,'state':state,'message':message,'updated':time.time(),**extra})
    def create(self,body):
        if not 1<=len(body)<=MAX_IMAGE:raise ValueError('画像は16MBまで')
        d=self.root/uuid.uuid4().hex;d.mkdir(mode=0o700)
        try:
            (d/'source.img').write_bytes(body);meta=normalize(d/'source.img',d/'reference.png');write(d/'image.json',meta)
            try:trace=auto_trace(d/'reference.png',self.model)
            except Exception as e:trace={'polygons':{},'notes':{},'method':'manual required','warning':str(e)}
            write(d/'trace.json',trace);self.status(d,'ready','輪郭を確認し、回帰を実行してください。')
            return {**load(d/'status.json'),'image':meta,'trace':trace}
        except Exception:
            self.status(d,'failed','画像読み込み失敗');raise
    def start(self,key,params):
        d=self.job(key)
        rounds=params.get('rounds');polygons=params.get('polygons')
        if params.get('approve_new_frame') is not True or type(rounds) is not int or not 1<=rounds<=5:
            raise ValueError('新規回帰枠の承認（1〜5回）が必要です')
        if not isinstance(polygons,dict):raise ValueError('輪郭データが必要です')
        with self.lock:
            if load(d/'status.json')['state']!='ready' or (d/'approval.json').exists():raise ValueError('このジョブの回帰枠は既に使用済み')
            if self.active is not None:raise ValueError('他の回帰を処理中です')
            # Validate all contours / run provenance before consuming a frame.
            meta=load(d/'image.json');build_target(self.source,d/'reference.png',polygons,meta,d/'target.json',
                ('automatic unreviewed visible contours' if params.get('contour_source')=='automatic' else 'viewer manually confirmed contours'))
            if sha(self.source)!=self.sha:raise ValueError('共通モデルのSHAが変化しました')
            write(d/'approval.json',{'approved_new_frame':True,'rounds_cap':rounds,'max_candidates_per_round':100,
                 'approved_at':time.time(),'source_sha256':self.sha,'target_sha256':sha(d/'target.json'),'previous_history_preserved':True})
            self.status(d,'running','回帰バッチ実行中',rounds_cap=rounds,rounds_done=0)
            self.active=d.name
        threading.Thread(target=self._run,args=(d,rounds),daemon=True).start()
        return load(d/'status.json')
    def _run(self,d,rounds):
        try:
            with (d/'batch.log').open('wb') as log:
                # Subprocess isolates optimizer state and keeps API responsive.
                cp=subprocess.run([sys.executable,str(HERE/'numeric/portrait_live_fit.py'),str(self.source),str(d/'target.json'),
                      str(d/'fit'),'--rounds',str(rounds),'--authorization','viewer-approved-new-frame'],stdout=log,stderr=subprocess.STDOUT,timeout=7200)
            if cp.returncode:raise RuntimeError('回帰バッチが失敗しました。履歴は保持されています。')
            hist=load(d/'fit/history.json');write(d/'history.json',hist)
            best=load(d/'fit/best.json');selected=Path(best['best_file'])
            if sha(self.source)!=self.sha:raise ValueError('共通モデルのSHAが変化しました')
            shutil.copyfile(selected,d/'editable.glb')
            geometry=final_geometry_audit(self.source,d/'editable.glb',d)
            report=compact(d/'editable.glb',d/'review.glb',d/'compact.json')
            final=LiveMeasure(d/'review.glb',d/'target.json').measure(detail=True)
            baseline=load(d/'fit/baseline.json')
            if max(abs(final['visible_iou'][k]-best['metrics']['visible_iou'][k]) for k in final['visible_iou'])>.002:raise ValueError('最終GLB再測定差')
            comparison(LiveMeasure(d/'review.glb',d/'target.json'),d/'reference.png',d/'projection.png')
            warning=None
            if self.render:
                with (d/'render.log').open('wb') as log:
                    try:
                        q=subprocess.run(['blender','-b','-t','2','-P',str(HERE/'render_anatomical_review_v10.py'),'--',str(d/'review.glb'),str(d/'front.png'),'--samples','16','--size','512','--threads','2'],stdout=log,stderr=subprocess.STDOUT,timeout=240)
                        if q.returncode or not (d/'front.png').exists():warning='正面レンダリング失敗（GLB出力・投影は成功）'
                    except (OSError,subprocess.TimeoutExpired):warning='正面レンダリング失敗（GLB出力・投影は成功）'
            receipt={'source_sha256':self.sha,'reference_sha256':load(d/'image.json')['source_sha256'],'glb_sha256':sha(d/'review.glb'),
               'editable_sha256':sha(d/'editable.glb'),'rounds_used':len(hist),'rounds_cap':rounds,'candidate_counts':[h['attempts_used'] for h in hist],
               'baseline':baseline,'metrics':final,'review_bytes':(d/'review.glb').stat().st_size,'review_equivalence':report['equivalence'],'final_geometry_audit':geometry,
               'all_visible_parts_90':min(final['visible_iou'].values())>=.90,'quality_approved':False,
               'scope':'V13 eyes/iris/pupil/visible forehead only; not whole face likeness; occluded anatomy, nose, mouth and RGB not optimized',
               'warning':warning}
            write(d/'receipt.json',receipt);self.status(d,'completed','GLB生成・再計測完了（正式品質承認ではありません）',rounds_done=len(hist),rounds_cap=rounds)
        except Exception as e:
            self.status(d,'failed',str(e))
        finally:
            with self.lock:self.active=None
    def poll(self,key):
        d=self.job(key);x=load(d/'status.json')
        if x['state']=='running' and (d/'fit/history.json').exists():
            try:x['rounds_done']=len(load(d/'fit/history.json'))
            except (ValueError,OSError):pass
        if (d/'batch.log').exists():
            with (d/'batch.log').open('rb') as f:f.seek(max(0,(d/'batch.log').stat().st_size-1800));x['log']=f.read().decode('utf-8','replace')
        if x['state']=='completed':x['receipt']=load(d/'receipt.json');x['files']=[n for n in FILES if (d/n).is_file()]
        return x

def server(store,web,port=8765):
    web=Path(web).resolve()
    class Handler(BaseHTTPRequestHandler):
        def json(self,obj,status=200):
            b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
        def trusted(self):
            host=self.headers.get('Host','')
            if host not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):raise ValueError('Loopback Host required')
            origin=self.headers.get('Origin')
            if origin and origin!=f'http://{host}':raise ValueError('Same-origin request required')
        def file(self,path):
            if not path.is_file():raise FileNotFoundError('File not found')
            self.send_response(200);self.send_header('Content-Type','model/gltf-binary' if path.suffix=='.glb' else (mimetypes.guess_type(path.name)[0] or 'application/octet-stream'))
            self.send_header('Content-Length',str(path.stat().st_size));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            with path.open('rb') as f:shutil.copyfileobj(f,self.wfile,1<<20)
        def do_GET(self):
            try:
                self.trusted();p=urlsplit(self.path).path
                if p=='/api/health':return self.json({'service':'silver-reign-face-viewer-v1','source_sha256':store.sha,'max_rounds':5,'max_candidates_per_round':100})
                m=re.fullmatch(r'/api/jobs/([a-f0-9]{32})(?:/([a-z.]+))?',p)
                if m:
                    if m[2] is None:return self.json(store.poll(m[1]))
                    if m[2] not in FILES:raise FileNotFoundError('File not found')
                    job=store.job(m[1])
                    if m[2] in ('review.glb','editable.glb','receipt.json','projection.png','front.png','history.json') and load(job/'status.json')['state']!='completed':raise FileNotFoundError('Result not completed')
                    return self.file(job/m[2])
                if p in ('/','/dev2-menu.html'):return self.file(web/'dev2-menu.html')
                if p in ('/dev2-face-regression-viewer.html','/dev2-face-regression-viewer.js'):return self.file(web/p[1:])
                raise FileNotFoundError('Not found')
            except FileNotFoundError as e:self.json({'error':str(e)},404)
            except (ValueError,PermissionError) as e:self.json({'error':str(e)},400)
            except (BrokenPipeError,ConnectionResetError):pass
        def do_POST(self):
            try:
                self.trusted()
                if self.headers.get('X-SR-Request')!='face-viewer-v1':raise ValueError('Viewer request header required')
                p=urlsplit(self.path).path;n=int(self.headers.get('Content-Length','0'))
                if p=='/api/jobs':
                    if not 1<=n<=MAX_IMAGE:raise ValueError('画像は16MBまで')
                    if self.headers.get('Content-Type','').split(';')[0] not in ('image/png','image/jpeg','image/webp','application/octet-stream'):raise ValueError('画像形式を確認してください')
                    return self.json(store.create(self.rfile.read(n)),201)
                m=re.fullmatch(r'/api/jobs/([a-f0-9]{32})/start',p)
                if not m:raise FileNotFoundError('Not found')
                if not 1<=n<=300000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('JSON size/type')
                params=json.loads(self.rfile.read(n));return self.json(store.start(m[1],params),202)
            except FileNotFoundError as e:self.json({'error':str(e)},404)
            except Exception as e:self.json({'error':str(e)},400)
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True);p.add_argument('--jobs',required=True)
    p.add_argument('--web-root',default=str(HERE.parents[3]) if len(HERE.parents)>3 else '.')
    p.add_argument('--face-model');p.add_argument('--port',type=int,default=8765);p.add_argument('--no-render',action='store_true')
    a=p.parse_args();s=Store(a.source,a.jobs,a.face_model,not a.no_render);h=server(s,a.web_root,a.port)
    print(f'http://127.0.0.1:{h.server_port}/dev2-menu.html',flush=True);h.serve_forever()
