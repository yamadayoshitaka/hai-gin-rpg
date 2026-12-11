#!/usr/bin/env python3
"""Package only studio entry points, with pinned public runtime asset fallback."""
import json, os, re, shutil, subprocess
from pathlib import Path
root=Path.cwd()
out=root/'studio-dist'
if out.exists(): shutil.rmtree(out)
out.mkdir()
sha=os.environ['GITHUB_SHA']
assert re.fullmatch(r'[0-9a-f]{40}',sha)
pages=['face-regression-viewer.html','body-action-studio.html','equipment-studio.html','glb-viewer.html','object-list.html']
for name in pages:
    s=(root/name).read_text(encoding='utf-8')
    s=s.replace('</head>',f'<meta name="hai-gin-studio-sha" content="{sha}"></head>',1)
    # Do not link from the development studio back into the game.
    s=re.sub(r'<a\b[^>]*\bhref=["\'](?:\./)?(?:index|game|town-hub|world-map|tactics-wireframe)\.html(?:[?#][^"\']*)?["\'][^>]*>[\s\S]*?</a>','',s,flags=re.I)
    (out/name).write_text(s,encoding='utf-8')
    for i,script in enumerate(re.findall(r'<script\s+type=["\']module["\']\s*>([\s\S]*?)</script>',s)):
        temp=out/f'.check-{i}.mjs'
        temp.write_text(script,encoding='utf-8')
        subprocess.run(['node','--check',str(temp)],check=True)
        temp.unlink()
# Preserve local JS module resolution, including shared modules. No game entry points.
for prefix in ['src','assets/equipment-studio','assets/character-review','assets/arena-ground','data/character-system']:
    src=root/prefix
    if not src.is_dir(): continue
    for p in src.rglob('*'):
        if not p.is_file() or p.is_symlink() or p.stat().st_size>24*1024*1024: continue
        if p.suffix.lower() not in {'.js','.mjs','.json','.glb','.gltf','.bin','.png','.jpg','.jpeg','.webp','.svg','.css','.ogg','.mp3','.wav'}: continue
        dest=out/p.relative_to(root);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
(out/'release.json').write_text(json.dumps({'scope':'studio','sha':sha,'pages':pages},indent=2)+'\n')
(out/'index.html').write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=face-regression-viewer.html"><a href="face-regression-viewer.html">顔回帰ビューア</a>')
assert not (out/'game.html').exists()
print('Studio only:',sum(p.is_file() for p in out.rglob('*')),'files')
