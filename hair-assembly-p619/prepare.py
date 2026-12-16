from pathlib import Path
from PIL import Image
import zipfile,hashlib,json,sys,io
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
manifest={}
with zipfile.ZipFile(src) as z:
    assert z.testzip() is None
    for name in z.namelist():
        p=Path(name)
        if p.stem not in ('11025','11033','11034','11041'):continue
        b=z.read(name);im=Image.open(io.BytesIO(b)).convert('RGB')
        im.save(out/(p.stem+'.png'));manifest[p.stem]={'sha256':hashlib.sha256(b).hexdigest(),'size':im.size}
        if p.stem=='11041':
            w,h=im.size
            assert 1.20<w/h<1.30
            for y in range(4):
                for x in range(5):
                    im.crop((round(x*w/5)+3,round(y*h/4)+3,round((x+1)*w/5)-3,round((y+1)*h/4)-3)).save(out/f'r{y+1}c{x+1}.png')
assert len(manifest)==4
# The photo closeup is used as the directional fiber texture, not a gray-background card.
im=Image.open(out/'r4c5.png');w,h=im.size
im.crop((int(w*.08),int(h*.12),int(w*.38),int(h*.88))).resize((256,512),Image.Resampling.LANCZOS).save(out/'fiber.png')
# Isolate the full-size rear strand silhouette using color distance to neutral gray.
im=Image.open(out/'11033.png').resize((384,384))
mask=Image.new('L',im.size)
mask.putdata([255 if max(r,g,b)-min(r,g,b)>13 and r>b+9 else 0 for r,g,b in im.getdata()])
mask.save(out/'rear-mask.png')
(out/'source.json').write_text(json.dumps({'sources':manifest,'grid':{'columns':5,'rows':4,'roles':{'r1c1':'front','r1c5':'rear','r2c4':'crown','r2c5':'underside','r3c1':'fringe','r3c2':'side left','r3c3':'side right','r3c4':'rear braided cap','r3c5':'rear locks','r4c1':'braid','r4c2':'bun','r4c3':'tiara','r4c4':'earrings','r4c5':'fiber texture'}},'previous_layout_corrected':True},indent=2))
# Measure the isolated rear reference's six tapered columns at each height.
# Centers are traced from the actual image; nearest-center assignment separates adjacent locks.
centers=[.18,.32,.44,.55,.69,.82]
profiles=[]
for j,c in enumerate(centers):
    rows=[]
    for y in range(40,350,8):
        xs=[x for x in range(384) if mask.getpixel((x,y)) and min(range(6),key=lambda k:abs(x/384-centers[k]))==j]
        rows.append({'y':y/384,'width':(max(xs)-min(xs)+1)/384 if xs else 0,'center':sum(xs)/len(xs)/384 if xs else c})
    profiles.append(rows)
(out/'rear-profile.json').write_text(json.dumps(profiles))
