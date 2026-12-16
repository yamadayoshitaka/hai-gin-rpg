"""Validate immutable master records and materialize selected inputs."""
import argparse,hashlib,json,pathlib,re,shutil,urllib.request,zipfile
P=pathlib.Path
p=argparse.ArgumentParser()
for k in ['reference','head','baseline','mode','parts','name','work','results']:
    p.add_argument('--'+k,default='')
a=p.parse_args();root=P.cwd();work=P(a.work);work.mkdir(parents=True,exist_ok=True)
reg=json.loads((root/'hair-studio-p620/registry.json').read_text())
resultfile=P(a.results);history=json.loads(resultfile.read_text()) if resultfile.is_file() else {'outputs':[],'parts':[]}
assert reg['schema']==1
def select(items,id,req=True):
    if not id and not req:return None
    assert re.fullmatch(r'[a-zA-Z0-9_-]{1,100}',id),id
    matches=[x for x in items if x['id']==id and x.get('active',True)]
    assert len(matches)==1, f'Unknown or deleted asset: {id}'
    return matches[0]
r=select(reg['references'],a.reference);h=select(reg['heads'],a.head)
b=select(reg['outputs']+history['outputs'],a.baseline,False)
if b:assert b.get('head')==h['id'],'Baseline is attached to a different head version'
assert a.mode in ['full','parts','assembly']
assert re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',a.name), 'Output ID: 1-48 ASCII letters, digits, - or _'
def materialize(record,dest):
    s=record['source'];path=s['path'];assert not path.startswith('/') and '..' not in P(path).parts
    if s['type']=='repo':
        assert path=='altea_p619_references.zip' or path.startswith('hair-studio-p620/assets/')
        shutil.copyfile(root/path,dest)
    elif s['type']=='pages':
        assert path.startswith('hair-studio/')
        url='https://yamadayoshitaka.github.io/hai-gin-rpg/'+path
        try:
            with urllib.request.urlopen(url,timeout=120) as res,dest.open('wb') as f:shutil.copyfileobj(res,f)
        except Exception:
            assert path.startswith('hair-studio/parts/altea/'), 'No exact fallback for selected asset'
            fallback=P('/tmp/p620-seed-fallback')/P(path).name
            if not fallback.is_file():raise
            shutil.copyfile(fallback,dest)
    else:raise ValueError('Unknown source')
    if record.get('sha256'):assert hashlib.sha256(dest.read_bytes()).hexdigest()==record['sha256']
    assert dest.stat().st_size>12
def glb(record,dest):
    materialize(record,dest)
    with dest.open('rb') as f:assert f.read(4)==b'glTF','Invalid GLB'
materialize(r,work/'references.zip')
assert zipfile.is_zipfile(work/'references.zip')
glb(h,work/'head.glb')
if b:glb(b,work/'baseline.glb')
chosen=[]
for id in filter(None,a.parts.split(',')):
    x=select(history['parts'],id);file=work/(id+'.glb');glb(x,file);chosen.append({**x,'local':str(file.resolve())})
if a.mode=='assembly':assert chosen or b,'Assembly needs registered parts or same-head baseline'
(work/'request.json').write_text(json.dumps({'head':h,'reference':r,'baseline':b,'mode':a.mode,'name':a.name,'parts':chosen},ensure_ascii=False,indent=2))
