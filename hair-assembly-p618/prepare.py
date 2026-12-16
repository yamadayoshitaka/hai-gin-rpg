"""PIN P615 original sources, extract RGBA and reference textures."""
from PIL import Image
from pathlib import Path
import hashlib,json,sys
root,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
meta=json.loads((root/'p615-source-manifest.json').read_text())['files']
for name in ('11023.webp','11024.webp','11026.webp','11027.webp','11028.webp','11035.webp'):
 p=root/'references'/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==meta[name]['sha256']
 im=Image.open(p).convert('RGBA');assert list(im.size)==[meta[name]['width'],meta[name]['height']]
 im.save(out/(p.stem+'.png'))
 im.thumbnail((768,768),Image.Resampling.LANCZOS)
 (out/(p.stem+'.rgba')).write_bytes(im.tobytes())
 (out/(p.stem+'.json')).write_text(json.dumps({'analysis_size':list(im.size),'source_sha256':meta[name]['sha256']}))
