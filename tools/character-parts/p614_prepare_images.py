"""Make lossless raw 512px input for actual registered-image CI (no synthetic source)."""
import sys,json
from pathlib import Path
from PIL import Image
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
reg=json.loads((root/'manifest-p608.json').read_text())
for c in ('lucia','altea'):
 for v,q in reg['characters'][c]['hair']['views'].items():
  assert q['source_kind']=='assy'
  img=Image.open(root/q['url']).convert('RGBA')
  mask=Image.open(root/q['mask']).convert('L')
  w,h=img.size;scale=min(512/w,512/h);rw,rh=round(w*scale),round(h*scale);x,y=(512-rw)//2,(512-rh)//2
  im=Image.new('RGBA',(512,512),'white');im.paste(img.resize((rw,rh),Image.Resampling.BILINEAR),(x,y))
  ma=Image.new('L',(512,512),0);ma.paste(mask.resize((rw,rh),Image.Resampling.NEAREST),(x,y))
  prefix=out/f'{c}-{v}';prefix.with_suffix('.rgba').write_bytes(im.tobytes());prefix.with_suffix('.mask').write_bytes(bytes(1 if t>127 else 0 for t in ma.tobytes()));prefix.with_suffix('.json').write_text(json.dumps({'x':x,'y':y,'w':rw,'h':rh}))
