"""Immutable four-view intake. Historical Lucia originals are verified by P612 hashes."""
import json, hashlib, shutil, sys, re
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import binary_closing, binary_fill_holes, label
root=Path('character-studio-p621'); out=Path(sys.argv[1]); source=Path(sys.argv[2]); cid=sys.argv[3]
out.mkdir(parents=True,exist_ok=True)
reg=json.loads((root/'registry.json').read_text()); assert len(reg['characters'])==42
master=json.loads(Path('data/character-system/character-profile-master.json').read_text()); assert all(c['masterId'] in {m['id'] for m in master['characters']} for c in reg['characters'] if c['masterId'])
c=next(c for c in reg['characters'] if c['id']==cid); r=c['registration'];assert r and r['active'],'Four views not registered'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(base,s):
    p=(base/s).resolve();assert p.is_relative_to(base.resolve());return p
def copy(p,q,expected=None):
    assert p.is_file() and (not expected or digest(p)==expected),str(p)
    shutil.copyfile(p,q)
views=['front','left','right','rear'];audit={}
if r['type']=='seed':
    assert cid=='lucia'
    m=json.loads((source/'manifest-p608.json').read_text())['characters'][cid]['hair']['views']
    for v in views:
        keys={'front':['front'],'rear':['rear','back'],'left':['left','side-left','left_side'],'right':['right','side-right','right_side']}[v]
        k=next((k for k in keys if k in m),None);assert k is not None,(v,list(m))
        q=m[k];assert q['source_kind']=='assy'
        copy(safe(source,q['url']),out/(v+'.original'),q['sha256'])
        copy(safe(source,q['mask']),out/(v+'.hair-mask'),q['mask_sha256'])
        audit[v]={'source':q['url'],'sha256':q['sha256'],'mask_sha256':q['mask_sha256']}
    model=source/cid/'model'
    copy(model/'lucia_skinhead.glb',out/'head.glb')
    if (model/'lucia_hair_base.glb').exists():copy(model/'lucia_hair_base.glb',out/'legacy-hair.glb')
else:
    for v in views:
        q=r['views'][v];p=safe(root,q['path'].removeprefix('character-studio-p621/'));copy(p,out/(v+'.original'),q['sha256']);audit[v]={'source':q['path'],'sha256':q['sha256']}
    if r.get('head'):
        q=r['head'];copy(safe(root,q['path'].removeprefix('character-studio-p621/')),out/'head.glb',q['sha256'])
stats={};N=72
for v in views:
    im=Image.open(out/(v+'.original')).convert('RGBA'); im.thumbnail((2048,2048));im.save(out/(v+'-reference.png'))
    if (out/(v+'.hair-mask')).exists():
        mask=np.array(Image.open(out/(v+'.hair-mask')).convert('L').resize(im.size,Image.Resampling.NEAREST))>127
    else:
        a=np.array(im);rgb=a[:,:,:3].astype(float);alpha=a[:,:,3]
        edge=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
        bg=np.median(edge,axis=0)
        if np.mean(alpha<10)>.05:mask=alpha>100
        else:
            assert np.percentile(np.linalg.norm(edge-bg,axis=1),65)<35,'Use transparent or uniform-background directional originals'
            mask=np.linalg.norm(rgb-bg,axis=2)>24
        mask=binary_fill_holes(binary_closing(mask));labs,n=label(mask);counts=np.bincount(labs.ravel());counts[0]=0;mask=np.isin(labs,np.where(counts>max(15,mask.size*.001))[0])
    y,x=np.where(mask);assert len(x)>20 and len(x)<mask.size*.98,v
    x0,x1,y0,y1=x.min(),x.max()+1,y.min(),y.max()+1
    Image.fromarray(mask[y0:y1,x0:x1].astype('uint8')*255).resize((N,N),Image.Resampling.NEAREST).save(out/(v+'-mask.png'))
    im.crop((x0,y0,x1,y1)).convert('RGB').resize((N,N)).save(out/(v+'-color.png'))
    stats[v]={'aspect':float((x1-x0)/(y1-y0)),'mask_fraction':float(mask.mean())}
(out/'views.json').write_text(json.dumps(stats))
(out/'request.json').write_text(json.dumps({'character':cid,'version':r['version'],'type':r['type'],'reference':{'id':r['version']},'mode':'full','parts':[],'dialogue':r.get('dialogue',''),'prompt':r.get('prompt',''),'source_audit':audit,'head_sha256':digest(out/'head.glb') if (out/'head.glb').exists() else None},ensure_ascii=False,indent=2))
print('P621 registered four exact views:',cid,audit)
