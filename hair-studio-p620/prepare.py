"""Conservative hair-only masks from a ZIP with named views, alpha or flat neutral backgrounds."""
import json,sys,zipfile,io
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import binary_closing,binary_fill_holes,label
work=Path(sys.argv[1]);req=json.loads((work/'request.json').read_text())
views=['front','rear','left','right','crown'];names={}
with zipfile.ZipFile(work/'references.zip') as z:
    assert len(z.infolist())<=100 and sum(x.file_size for x in z.infolist())<=200_000_000,'ZIP limits'
    if req['reference']['format']=='altea-sheet-v1':
        n=next(n for n in z.namelist() if Path(n).stem=='11041');im=Image.open(io.BytesIO(z.read(n))).convert('RGBA')
        for name,(row,col) in {'front':(0,0),'rear':(0,4),'left':(1,1),'right':(0,2),'crown':(1,3)}.items():
            w,h=im.size;names[name]=im.crop((round(col*w/5)+4,round(row*h/4)+4,round((col+1)*w/5)-4,round((row+1)*h/4)-4))
    else:
        for n in z.namelist():
            stem=Path(n).stem.lower()
            if stem in views:
                assert stem not in names,'Duplicate view'
                names[stem]=Image.open(io.BytesIO(z.read(n))).convert('RGBA')
assert 'front' in names and ('rear' in names or 'left' in names or 'right' in names),'Need front and one other hair-only view'
N=72;stats={}
for name,im in names.items():
    im.thumbnail((1024,1024));rgb=np.array(im);alpha=rgb[:,:,3];c=rgb[:,:,:3].astype(float)
    if alpha.min()<10 and np.mean(alpha<10)>.05:mask=alpha>100
    else:
        edge=np.concatenate([c[0],c[-1],c[:,0],c[:,-1]])
        bg=np.median(edge,axis=0)
        assert np.percentile(np.linalg.norm(edge-bg,axis=1),65)<32,'Use transparent or flat background hair-only images'
        mask=np.linalg.norm(c-bg,axis=2)>22
    mask=binary_closing(mask,iterations=1);labs,n=label(mask)
    counts=np.bincount(labs.ravel());counts[0]=0
    keep=np.where(counts>max(10,.002*mask.size))[0];mask=np.isin(labs,keep)
    ys,xs=np.nonzero(mask);assert len(xs)>mask.size*.025 and len(xs)<mask.size*.95,name
    y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    m=Image.fromarray(mask[y0:y1,x0:x1].astype('uint8')*255).resize((N,N),Image.Resampling.NEAREST)
    color=Image.fromarray(c[y0:y1,x0:x1].astype('uint8')).resize((N,N))
    m.save(work/(name+'-mask.png'));color.save(work/(name+'-color.png'))
    stats[name]={'mask_fraction':float(np.mean(np.array(m)>0)),'aspect':(x1-x0)/(y1-y0),'rgb':np.median(c[mask],axis=0).tolist()}
    im.save(work/(name+'-reference.png'))
(work/'views.json').write_text(json.dumps(stats,indent=2))
