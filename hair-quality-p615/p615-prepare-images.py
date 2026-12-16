from PIL import Image
from pathlib import Path
import sys,hashlib,json
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((root/'p615-source-manifest.json').read_text())['files']
for name,meta in manifest.items():
 p=root/'references'/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256'], f'unexpected source bytes: {name}'
 im=Image.open(p).convert('RGBA')
 assert tuple(im.size)==(meta['width'],meta['height'])
 info={'size':list(im.size),'sha256':meta['sha256']}
 im.thumbnail((768,768),Image.Resampling.LANCZOS)
 info['analysis_size']=list(im.size)
 (out/(p.stem+'.rgba')).write_bytes(im.tobytes())
 (out/(p.stem+'.json')).write_text(json.dumps(info))
