"""Evaluate base and three Blender candidates on frozen source views and closure.
A passing numeric gate is not appearance approval."""
from pathlib import Path
import sys,json,struct,hashlib
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, binary_erosion
work=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(work))
from render_actual import load,render
base=work/'Garan_P163_PARTS_INTERMEDIATE.glb'
views=[(k,a,o,1.5,work/'garan'/('hair_'+k+'_mask.png'),work/'garan'/(k+'.png')) for k,a,o in [('front',0,[220,327]),('side',-90,[238,331]),('back',180,[216,327])]]
for v in json.loads((work/'new_reference_profile.json').read_text())['views']:
 if v['name'].startswith('oblique'):views.append((v['name'],v['angle'],v['offset'],v['scales'][0],work/v['mask'],work/(v['name']+'.png')))
def audit(path):
 s=load(path); names=list(s)
 d={'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'views':{},'closure':{},'releaseApproved':False}
 for key,a,off,scale,mp,rp in views:
  ref=np.asarray(Image.open(rp).convert('RGB'),float); mask=np.asarray(Image.open(mp).convert('L'))>127
  im,_,ids=render(s,a,W=mask.shape[1],H=mask.shape[0],scale=scale,off=np.array(off))
  hair=np.isin(ids,[i for i,k in enumerate(names) if k.startswith('hair_')]); head=ids==names.index('head_neck')
  holes=binary_erosion(binary_fill_holes(hair),iterations=1)&mask&head
  # Fixed source hair ROI: penalize all uncovered source hair pixels too.
  d['views'][key]={'hairIoU':float((mask&hair).sum()/max(1,(mask|hair).sum())),'internalScalpPixels':int(holes.sum()),'hairRGBMAE':float(np.abs(np.asarray(im,float)-ref)[mask].mean())}
  overlay=Image.blend(Image.fromarray(ref.astype('uint8')),im.convert('RGB'),.5)
  overlay.save(out/(path.stem+'_'+key+'_overlay.jpg'),quality=91)
 center=s['oral_cavity'][0].mean(0)*1000
 for a in (0,35,-35):
  for state in ('','M','blink'):
   _,counts,_=render(s,a,state,W=432,H=432,scale=1.5,off=np.array([220,327]))
   keys=('eye_',) if state=='blink' else ('teeth_','tongue')
   d['closure'][f'{a}_{state or "neutral"}']=sum(v for k,v in counts.items() if k.startswith(keys))
  for state in ('','M'):
   _,counts,_=render(s,a,state,W=320,H=240,scale=3.4,off=np.array([160,110+center[1]*3.4]))
   d['closure'][f'{a}_{state or "neutral"}_oral_zoom']=sum(v for k,v in counts.items() if k.startswith(('teeth_','tongue')))
 return d
def gltf(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+n]),b[28+n:]
g0,b0=gltf(base); baseline=audit(base)
results=[]
for p in sorted(out.glob('candidate-*.glb')):
 g,b=gltf(p)
 assert b[:len(b0)]==b0, 'Original binary data was modified'
 assert g['animations']==g0['animations'] and g['skins']==g0['skins']
 a=audit(p)
 checks=[]
 for key,old in baseline['views'].items():
  new=a['views'][key]
  checks.extend([new['hairIoU']>=old['hairIoU']-.002,new['internalScalpPixels']<=old['internalScalpPixels'],new['hairRGBMAE']<=old['hairRGBMAE']])
 checks.extend(v<=baseline['closure'][k] and v==0 for k,v in a['closure'].items())
 # No forced choice. Numerical improvement is only a screening gate.
 olderr=sum(v['hairRGBMAE'] for v in baseline['views'].values())
 newerr=sum(v['hairRGBMAE'] for v in a['views'].values())
 a['acceptedForReview']=all(checks) and newerr<olderr
 a['score']=newerr
 a['checksPassed']=sum(checks); a['checksTotal']=len(checks)
 print(json.dumps({'file':p.name,'checksPassed':sum(checks),'checksTotal':len(checks),'score':newerr,'baselineScore':olderr,'acceptedForReview':a['acceptedForReview'],'views':a['views'],'closure':a['closure']}),flush=True)
 results.append(a)
accepted=[a for a in results if a['acceptedForReview']]
best=min(accepted,key=lambda a:a['score']) if accepted else None
report={'baseline':baseline,'candidates':results,'selected':best,'releaseApproved':False,'note':'Numerical screening only; original-view overlays and Blender render still require appearance review.'}
(out/'candidate-audit.json').write_text(json.dumps(report,indent=2))
if best:
 import shutil
 shutil.copyfile(out/best['file'],out/'Garan_P163_BLENDER_REVIEW.glb')
 print('REVIEW candidate selected:',best['file'])
else:
 print('BLOCKED: no Blender candidate meets closure and no-regression gate')
