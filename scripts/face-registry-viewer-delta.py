"""Overlay only the face review on the last verified public Pages archive."""
import hashlib,json,os,re,sys,tarfile
from pathlib import Path
archive=Path(sys.argv[1]);out=Path('pages-dist');out.mkdir()
base='f2dce0145960d64776b7d2960967a4f97e54224f'
with tarfile.open(archive,'r:*') as tar:
    for member in tar:
        if not(member.isfile() or member.isdir()):
            raise ValueError('Unexpected archive member: '+member.name)
        tar.extract(member,out,filter='data')
release=out/'release.json'
r=json.loads(release.read_text())
assert r['sha']==base,'wrong verified base'
target=out/'glb-viewer.html'
old=target.read_text(encoding='utf-8')
# Fail rather than accidentally reverting a newer deployment.
assert target.read_bytes()==Path('/tmp/registry-live-viewer.html').read_bytes(),'live viewer differs from verified base'
live=json.loads(Path('/tmp/registry-live-release.json').read_text())
assert live['sha']==base,'live release differs from verified base'
assert live.get('face_review',{}).get('version')=='P130','expected published P130 base'
assert r.get('face_review')==live.get('face_review'),'live face review differs from archive'
boot=re.search(r'<script id="pages-asset-relay-bootstrap">[\s\S]*?</script>',old)
assert boot,'missing verified relay'
source=Path('glb-viewer.html').read_text(encoding='utf-8')
assert 'GLB専用モデルビューア v4.24 / 共通GLB台帳' in source
html=source.replace('</head>',boot.group(0)+'\n</head>',1)
html=re.sub(r'(<script\s+type=["\x27]module["\x27]\s*>)',r'\1\nawait window.__haiGinAssetRelayReady;\n',html)
href=re.search(r'id="bodyActionLink" href="([^"]+)"',old).group(1)
html,n=re.subn(r'(id="bodyActionLink" href=")[^"]+"',lambda m:m.group(1)+href+'"',html)
assert n==1
html=html.replace('<head>','<head><meta name="hai-gin-pages-sha" content="'+base+'"><meta name="hai-gin-face-review" content="registry">',1)
target.write_text(html,encoding='utf-8')
(out/'glb-viewer-v4.24.html').write_bytes(target.read_bytes())
# Preserve the base SHA: unrelated pending main changes were not deployed.
r['face_review']={'character':'shion','version':'registry','viewer_revision':os.environ['GITHUB_SHA'],'base_sha':base,'releaseApproved':False}
release.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Registry viewer isolated delta; production game base unchanged',base)
