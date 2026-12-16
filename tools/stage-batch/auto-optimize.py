"""Build immutable visual derivatives from registered GLBs; never change originals."""
import argparse, hashlib, json, pathlib, struct, subprocess, shutil, os, math, re
from urllib.parse import unquote, urlsplit
P=pathlib.Path
def read_glb(p):
    with p.open('rb') as f:
        magic,version,total=struct.unpack('<4sII',f.read(12))
        n,t=struct.unpack('<I4s',f.read(8))
        if magic!=b'glTF' or version!=2 or t!=b'JSON' or total!=p.stat().st_size: raise ValueError(str(p))
        return json.loads(f.read(n))
def metrics(p):
    g=read_glb(p); acc=g['accessors']; meshes=g.get('meshes',[])
    counts=[]
    for mesh in meshes:
        tris=draws=0
        for q in mesh['primitives']:
            if q.get('mode',4)!=4: continue
            tris+=acc[q.get('indices',q['attributes']['POSITION'])]['count']//3;draws+=1
        counts.append((tris,draws))
    nodes=g.get('nodes',[])
    tris=sum(counts[n['mesh']][0] for n in nodes if 'mesh' in n)
    draws=sum(counts[n['mesh']][1] for n in nodes if 'mesh' in n)
    return {'triangles':tris,'draws':draws,'bytes':p.stat().st_size},g
def resolve(root,base,url):
    u=urlsplit(url)
    if u.scheme or u.netloc: raise ValueError('nonlocal URL')
    path=(base/unquote(u.path)).resolve()
    if not path.is_relative_to(root) or not path.is_file(): raise ValueError('missing source '+str(path))
    return path
def select(rows,id):
    def match(a):return any(isinstance(a.get(k),str) and (a[k]==id or id in urlsplit(a[k]).path.split('/')) for k in ('id','name','url','glb'))
    def score(a):
        return 200*bool(a.get('shared_mapchip') and a.get('id')==id)+100*str(a.get('url',a.get('glb',''))).endswith('/materials/material-review.glb')+10*(a.get('id')==id)+5*bool(a.get('lod_variants'))
    return max((a for a in rows if match(a) and (a.get('url') or a.get('glb'))),key=score,default=None)
def protected(g):
    return bool(g.get('skins') or g.get('animations') or any(p.get('targets') or p.get('mode',4)!=4 for m in g.get('meshes',[]) for p in m['primitives']))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--site',required=True);ap.add_argument('--cli',required=True);ap.add_argument('--all',action='store_true');ap.add_argument('--catalog-only',action='store_true');a=ap.parse_args()
    root=P(a.site).resolve();base=root/'stage-output';out=root/'auto-optimized';out.mkdir(exist_ok=True)
    catalog=json.loads((base/'object-master.json').read_text());rows=catalog.get('models') or catalog.get('assets') or []
    plots=[] if a.catalog_only else json.loads((root/'capital-output/plots.json').read_text());ids={p['id'] for p in plots}|{'castle-grand-hall-v1'}
    if a.catalog_only: a.all=True;ids=set()
    if a.all:ids.update(r['id'] for r in rows if r.get('id') and (r.get('url') or r.get('glb')))
    cli_version=subprocess.check_output([a.cli,'--version'],text=True).strip()
    records={}; failures={}; skipped={};cache=P(os.getenv('AUTO_OPT_CACHE','/tmp/auto-opt-cache'));cache.mkdir(parents=True,exist_ok=True)
    for id in sorted(ids):
        e=select(rows,id)
        try:
            if not e:raise ValueError('Unregistered model')
            if a.catalog_only:
                try: source=resolve(root,base,e.get('url') or e['glb'])
                except ValueError as exc: skipped[id]=str(exc);continue
                if source.suffix.lower()!='.glb':skipped[id]='not an embedded GLB';continue
            else: source=resolve(root,base,e.get('url') or e['glb'])
            orig,g=metrics(source)
            if not orig['triangles']:raise ValueError('No triangle mesh')
            v=[dict(level=0,url='../'+source.relative_to(root).as_posix(),**orig)]
            digest=hashlib.sha256((sha(source)+sha(P(__file__))+cli_version+sha(P(__file__).with_name('blender-static-lod.py'))+'simplify-v2'+os.getenv('AUTO_OPT_BLENDER','0')).encode()).hexdigest();folder=out/digest;folder.mkdir(exist_ok=True)
            if not protected(g) and orig['triangles']>=1500 and not (a.catalog_only and e.get('lod_variants')):
                for level,ratio in [(1,.25),(2,.05)]:
                    name=f'lod-{level}.glb';cached=cache/(digest+'-'+name);dst=folder/name
                    try:
                        if not cached.exists():
                            tmp=folder/('tmp-'+name)
                            # Blender candidates are opt-in until visual and interaction regression validation.
                            if os.getenv('AUTO_OPT_BLENDER')=='1' and shutil.which('blender'):
                                try:
                                    subprocess.run(['blender','-b','--python-exit-code','1','-P',str(P(__file__).with_name('blender-static-lod.py')),'--',str(source),str(tmp),str(ratio)],check=True,timeout=150)
                                    bm,bg=metrics(tmp)
                                    if not 0<bm['triangles']<orig['triangles'] or len(bg.get('materials',[]))!=len(g.get('materials',[])):raise ValueError('Blender candidate audit')
                                except Exception as exc:
                                    print('Blender fallback',id,exc)
                                    tmp.unlink(missing_ok=True)
                            if not tmp.exists():
                                subprocess.run([a.cli,'simplify',str(source),str(tmp),'--ratio',str(ratio),'--error','0.08'],check=True,timeout=150)
                            m,h=metrics(tmp)
                            if not 0<m['triangles']<orig['triangles'] or len(h.get('materials',[]))!=len(g.get('materials',[])):raise ValueError('LOD geometry/material audit')
                            shutil.copy2(tmp,cached);tmp.unlink()
                        shutil.copy2(cached,dst);m,h=metrics(dst)
                        if not 0<m['triangles']<v[-1]['triangles'] or len(h.get('materials',[]))!=len(g.get('materials',[])):dst.unlink();continue
                        v.append(dict(level=level,url='./'+digest+'/'+name,**m))
                    except Exception as exc: print('LOD fallback',id,level,exc)
            # Generate candidate impostors for static exterior assets. Runtime activation
            # remains subject to visual acceptance; originals are unchanged.
            if not protected(g) and not a.catalog_only and re.search(r'(tree|house|shop|castle|tower|dungeon|rock|boulder|building|forest)', id, re.I):
                try:
                    image_cache=cache/(digest+'-impostor')
                    if not (image_cache/'impostor.json').is_file():
                        tmp=folder/'render'
                        subprocess.run(['blender','-b','--python-exit-code','1','-P','tools/stage-batch/tree-impostor.py','--',str(source),str(tmp)],check=True,timeout=600)
                        shutil.copytree(tmp,image_cache,dirs_exist_ok=True);shutil.rmtree(tmp)
                    target=folder/'impostor';shutil.copytree(image_cache,target,dirs_exist_ok=True)
                    meta=json.loads((target/'impostor.json').read_text())
                    frames=meta['frames'];assert len(frames)==8 and all((target/f['file']).is_file() for f in frames)
                    v.append(dict(level=3,kind='impostor',url='./'+digest+'/impostor/impostor.json',triangles=2,draws=1,bytes=8*512*512*4))
                except Exception as exc: print('Impostor fallback',id,exc)
            records[id]={'sourceHash':sha(source),'protected':protected(g),'variants':v}
        except Exception as exc:failures[id]=str(exc)
    report={'schema':1,'assets':records,'failures':failures,'skipped':skipped,'scope':'all registered' if a.all else 'placed capital assets'}
    (out/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    if failures:raise SystemExit('Missing or invalid registered sources: '+str(failures))
if __name__=='__main__':main()
