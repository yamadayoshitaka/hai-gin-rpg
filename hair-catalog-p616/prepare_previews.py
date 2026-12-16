import argparse,json,shutil
from pathlib import Path
from PIL import Image
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--legacy',type=Path,required=True);ap.add_argument('--female',type=Path,required=True);ap.add_argument('--archive-root',type=Path,required=True);ap.add_argument('--p615',type=Path,required=True);a=ap.parse_args();o=a.out
for d in ['preview','originals']:(o/d).mkdir(exist_ok=True)
def save(src,dest,size):
 im=Image.open(src).convert('RGB');im.thumbnail((size,size),Image.Resampling.LANCZOS);im.save(dest,quality=88)
roster=json.load(open(o/'roster.json'))['characters'];missing=[]
for c in roster:
 id=c['id'];r=c['legacyModelReference'];base=a.female if id=='commander-female' else a.legacy
 p=base/(r.get('face') or r['front'])
 if not p.exists():p=base/r['front']
 if p.is_file():save(p,o/'preview'/(id+'.webp'),340)
 else:
  # No invented or different person's picture.
  missing.append(id)
 if id in ['lucia','altea']:save(a.p615/'references'/('11129.webp' if id=='lucia' else '11028.webp'),o/'originals'/(id+'.webp'),512)
 elif c['originalCandidate']:
  p=a.archive_root/c['originalCandidate']
  if p.is_file():save(p,o/'originals'/(id+'.webp'),384)
  else:missing.append(id+'-portrait')
print('P616_PREVIEW',42-len([v for v in missing if not v.endswith('-portrait')]),'missing',missing)
(o/'preview-audit.json').write_text(json.dumps({'missing':missing,'legacyModelCount':len(list((o/'preview').glob('*.webp'))),'originalCandidateCount':len(list((o/'originals').glob('*.webp')))},indent=2))
