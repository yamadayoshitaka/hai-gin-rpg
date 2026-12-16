"""Adapt proven P619 exact-image generator outputs to P620 registry schema."""
import sys,json,shutil
from pathlib import Path
src,dst,old,work=map(Path,sys.argv[1:]);dst.mkdir(parents=True,exist_ok=True)
req=json.loads((work/'request.json').read_text())
bounds=json.loads((old/'assembly-audit.json').read_text())['skinBounds']
catalog=json.loads((src/'catalog.json').read_text());parts=[]
for p in catalog['parts']:
    # P618 fringe/braid/bun were standalone local-coordinate meshes, not reusable
    # in head-fit coordinates. Retain them in P619, register mounted P619 parts here.
    if not p.get('nodes'):continue
    target=dst/p['file'];shutil.copyfile(src/p['file'],target)
    parts.append({'slot':p['name'],'file':target.name,'bounds':bounds})
shutil.copyfile(src/'altea-skinhead.glb',dst/'head.glb')
if req['mode']!='parts':shutil.copyfile(src/'altea-hair.glb',dst/'hair.glb')
shutil.copyfile(src/'audit.json',dst/'audit.json')
(dst/'parts.json').write_text(json.dumps(parts,indent=2))
