#!/usr/bin/env python3
"""Publish only studio changes into the last verified live Pages artifact."""
import fnmatch, hashlib, json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path
archive,live,out=map(Path,sys.argv[1:4])
rev=os.environ['GITHUB_SHA']
assert re.fullmatch('[0-9a-f]{40}',rev)
if out.exists(): shutil.rmtree(out)
out.mkdir()
with tarfile.open(archive,'r:*') as t:
    for m in t:
        assert m.isfile() or m.isdir(),m.name
        t.extract(m,out,filter='data')
for p in ('release.json','game.html','index.html','body-action-studio.html','face-regression-viewer.html'):
    assert (out/p).read_bytes()==(live/('live-'+p)).read_bytes(), 'Live baseline mismatch: '+p
prior=out/'studio-release.json'
live_prior=live/'live-studio-release.json'
assert prior.exists()==live_prior.exists(),'Studio baseline mismatch'
if prior.exists():
    assert prior.read_bytes()==live_prior.read_bytes()
    old=json.loads(prior.read_text())['sha']
else:
    old=json.loads((out/'release.json').read_text())['sha']
assert re.fullmatch('[0-9a-f]{40}',old)
subprocess.run(['git','fetch','--no-tags','--depth=1','origin',old],check=True)
changes=set(subprocess.check_output(['git','diff','--name-only','--no-renames',old,rev],text=True).splitlines())
pages={'face-regression-viewer.html','body-action-studio.html','equipment-studio.html','glb-viewer.html','object-list.html'}
patterns=["assets/stage-models/**","src/p245-face-action.mjs","src/body-demographic-rig-v3.js","src/body-motion-refinement-v4.mjs","src/body-speech-v4.js","src/original-body-motion-v2.mjs","src/equipment-studio-*.js","src/equipment-studio-*.mjs","src/swordsman-arena-*.js","src/swordsman-quality-*.mjs","src/swordsman-regression-*.mjs","src/arena-*.js","src/arena-*.mjs","data/arena-magic-catalog-v1.json","data/character-system/character-profile-master.json","assets/equipment-studio/**","assets/character-review/**","assets/arena-ground/**"]
def permitted(p):
    return any(fnmatch.fnmatchcase(p,x) for x in patterns)
# Only the studio HTML and permitted changed dependencies are overlaid.
# No game entry pages, generated game assets, release metadata, or game SW are changed.
changes={p for p in changes if p in pages or permitted(p)}
stage_only=os.environ.get('STAGE_ONLY')=='1'
if stage_only:
    changes=set()
    pages=set()
else:
    changes.update(pages)
changes.update(p.as_posix() for p in Path('assets/stage-models').rglob('*') if p.is_file())
# Standalone stage review viewer; preserve all game bytes.
if Path('stage-asset-viewer.html').is_file():
    changes.add('stage-asset-viewer.html')
    pages.add('stage-asset-viewer.html')
baseline_size=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
before={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}
report={}
for name in sorted(changes):
    src=Path(name);dst=out/name
    if not src.is_file():
        if name in pages: raise RuntimeError('Studio entry point missing '+name)
        dst.unlink(missing_ok=True);report[name]='deleted';continue
    dst.parent.mkdir(parents=True,exist_ok=True)
    if name in pages:
        html=src.read_text(encoding='utf-8')
        previous=dst.read_text(encoding='utf-8') if dst.exists() else ''
        boot=re.search(r'<script id="pages-asset-relay-bootstrap">[\s\S]*?</script>',previous)
        photo=re.search(r'<meta name="arena-photo-ground"[^>]*>',previous)
        if boot and 'id="pages-asset-relay-bootstrap"' not in html:
            html=html.replace('</head>',boot.group(0)+'\n</head>',1)
            html=re.sub(r'(<script\s+type=["\']module["\']\s*>)',r'\1\nawait window.__haiGinAssetRelayReady;\n',html)
        if photo and 'name="arena-photo-ground"' not in html:
            html=html.replace('<head>','<head>'+photo.group(0),1)
        html=html.replace('</head>',f'<meta name="hai-gin-studio-sha" content="{rev}"></head>',1)
        dst.write_text(html,encoding='utf-8')
        for i,code in enumerate(re.findall(r'<script\s+type=["\']module["\']\s*>([\s\S]*?)</script>',html)):
            tmp=Path('/tmp')/f'studio-check-{i}.mjs'
            tmp.write_text(code,encoding='utf-8')
            subprocess.run(['node','--check',str(tmp)],check=True)
            tmp.unlink()
    else: shutil.copy2(src,dst)
    report[name]=hashlib.sha256(dst.read_bytes()).hexdigest()
# Maintain versioned GLB viewer alias without touching the game.
v=re.search(r'GLB専用モデルビューア (v[0-9.]+)',(out/'glb-viewer.html').read_text()).group(1)
alias='glb-viewer-'+v+'.html'
if not stage_only:
    shutil.copy2(out/'glb-viewer.html',out/alias)
    report[alias]=hashlib.sha256((out/alias).read_bytes()).hexdigest()
# Retire only obsolete review-only publication routes. Source git and the prior
# Pages archive remain intact. Current review assets (including P130) stay local.
legacy_dirs=('preview/r53-expression','preview/r53-male','preview/r53-hero','preview/face-v121-wip')
legacy_pages=('r53-blender-review.html','r53-expression-review.html')
def retired(name):
    return name in legacy_pages or any(name.startswith(p+'/') for p in legacy_dirs)
retiring=[] if stage_only else [name for name in before if retired(name)]
# Refuse pruning if ANY retained runtime text refers to a retired path or page.
# Scan basenames as well as complete paths to catch relative/constructed links.
tokens=[x.encode() for x in (*legacy_dirs,*legacy_pages)]
tokens.extend(p.rsplit('/',1)[-1].encode() for p in legacy_dirs)
for p in out.rglob('*'):
    if not p.is_file(): continue
    name=p.relative_to(out).as_posix()
    if name=='studio-release.json' or retired(name) or p.suffix.lower() not in {'.html','.js','.mjs','.json','.css','.gltf','.svg','.txt','.xml','.webmanifest'}: continue
    raw=p.read_bytes()
    hits=[t.decode() for t in tokens if t in raw]
    if hits: raise RuntimeError('Legacy preview still referenced by '+name+': '+', '.join(hits))
retired_bytes=sum((out/name).stat().st_size for name in retiring if (out/name).is_file())
for name in retiring:
    (out/name).unlink(missing_ok=True)
    report[name]='deleted'
for name in legacy_dirs:
    p=out/name
    if p.exists() and not stage_only: shutil.rmtree(p)
size=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
print('PAGES LEGACY PREVIEW RETIREMENT',len(retiring),'files',round(retired_bytes/1048576,2),'MiB removed; remaining',round(size/1048576,2),'MiB')
# Fail rather than send another oversized archive. No game files are removed.
# Existing verified large publications may be retained, but bound incremental growth.
assert size <= max(220*1048576, baseline_size + 16*1048576), 'Studio delta exceeds permitted growth over verified baseline'
if not stage_only: (out/'studio-release.json').write_text(json.dumps({'scope':'studio-delta','sha':rev,'previous_studio_sha':old,'game_release':json.loads((out/'release.json').read_text())['sha'],'files':report},ensure_ascii=False,indent=2)+'\n')
for name,digest in before.items():
    if name in report or name=='studio-release.json': continue
    assert (out/name).is_file() and hashlib.sha256((out/name).read_bytes()).hexdigest()==digest,'Unexpected game/public file modification '+name
for name in ('game.html','index.html','release.json'):
    assert (out/name).read_bytes()==(live/('live-'+name)).read_bytes()
print('PASS studio delta; all non-studio bytes preserved',json.dumps(report,ensure_ascii=False))
