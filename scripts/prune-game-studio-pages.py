#!/usr/bin/env python3
"""Remove authoring routes only after independent studio is available."""
import json,os,re,sys,urllib.request
from pathlib import Path
out=Path(sys.argv[1])
url=os.environ.get('STUDIO_PUBLIC_URL','').rstrip('/')
def result(value):
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('pruned='+value+'\n')
if not url:
    print('Dedicated studio URL not configured: retain existing review routes to prevent outage.')
    result('false');sys.exit(0)
assert url.startswith('https://') and 'github.io/hai-gin-rpg' not in url
def read(p):
    with urllib.request.urlopen(url+'/'+p,timeout=30) as r:return r.read()
release=json.loads(read('release.json'))
assert release['scope']=='studio' and re.fullmatch('[0-9a-f]{40}',release['sha'])
for p in ['face-regression-viewer.html','body-action-studio.html','equipment-studio.html']:
    assert release['sha'].encode() in read(p)
names={'face-regression-viewer.html','body-action-studio.html','equipment-studio.html','glb-viewer.html','face-mesh-studio.html','face-neutral-v120.html','face-neutral-v121.html','face-reconstruction-scheme.html','face-body-studio.html','character-face.html','face-precision-r18.html'}
names.update(p.name for p in out.glob('glb-viewer-*.html'))
for name in names:
    (out/name).unlink(missing_ok=True)
# Remove direct navigation links to deleted authoring pages, not game models.
pat=re.compile(r'<a\b[^>]*\bhref=["\'](?:\./)?(?:'+ '|'.join(map(re.escape,sorted(names)))+r')(?:[?#][^"\']*)?["\'][^>]*>[\s\S]*?</a>',re.I)
for p in out.glob('*.html'):
    s=p.read_text(encoding='utf-8');n=pat.sub('',s)
    if n!=s:p.write_text(n,encoding='utf-8')
assert (out/'game.html').is_file() and (out/'index.html').is_file()
result('true')
print('Removed studio routes from game publication only. Git sources and models untouched.')
