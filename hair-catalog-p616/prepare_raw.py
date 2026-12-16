from PIL import Image
import json,sys
from pathlib import Path
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
for p in json.load(open(root/'source-parts.json'))['parts']:
 if not p['geometryAvailable']:continue
 n=768 if p.get('p615Mode') else 384
 im=Image.open(root/p['mask']).convert('RGBA');im.thumbnail((n,n),Image.Resampling.BILINEAR);c=Image.new('RGBA',(n,n));c.paste(im,((n-im.width)//2,(n-im.height)//2));(dest/(p['id']+'.rgba')).write_bytes(c.tobytes())
