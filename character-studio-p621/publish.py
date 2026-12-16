from pathlib import Path
import json,sys,shutil,hashlib
base,src=map(Path,sys.argv[1:3]);run=sys.argv[3];studio=base/'character-studio/p621';studio.mkdir(parents=True,exist_ok=True)
req=json.loads((src/'request.json').read_text());assert (src/'candidate.glb').open('rb').read(4)==b'glTF'
assert (src/'passed.ok').read_text().strip()=='PASS'
histfile=studio/'results.json';hist=json.loads(histfile.read_text()) if histfile.exists() else {'runs':[]}
rel='runs/'+req['character']+'-'+run;dest=studio/rel;assert not dest.exists();shutil.copytree(src,dest,ignore=shutil.ignore_patterns('hull.npz','*.original','*.hair-mask'))
if req['type']=='seed':
    s=studio/'seed/lucia';s.mkdir(parents=True,exist_ok=True)
    for p in src.glob('*-reference.png'):
        if not (s/p.name).exists():shutil.copyfile(p,s/p.name)
hist['runs'].append({'run':run,'character':req['character'],'version':req['version'],'path':rel,'status':'candidate-only','files':sorted(p.name for p in dest.iterdir() if p.is_file() and p.suffix in ('.glb','.json','.wav','.png')),'sha256':hashlib.sha256((dest/'candidate.glb').read_bytes()).hexdigest()})
histfile.write_text(json.dumps(hist,ensure_ascii=False,indent=2))
for f in ('index.html','registry.json','preview.html'):shutil.copyfile(Path('character-studio-p621')/f,studio/f)
(studio/'action-candidates.json').write_text(json.dumps({'policy':'preview only; never override registered combat actions','candidates':hist['runs']},ensure_ascii=False,indent=2))
