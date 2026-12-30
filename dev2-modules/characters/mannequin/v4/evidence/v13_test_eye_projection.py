"""Generic no-hair projection response on actual mesh; no portrait fit."""
import argparse,json,time
from pathlib import Path
import numpy as np
from portrait_eyes_v13 import REGISTRY,fields
from portrait_projection_v11 import Projector,iou
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');a=p.parse_args()
z=Projector(a.source);sel=['ContinuousBody','Eyeball_L','Eyeball_R']+[n for n in z.old if n.startswith('Lashes_')]
base=z.raster(select=sel);fn={'lid':z.eye_mask,'canthus':z.eye_mask,'iris':z.iris_mask,'pupil':z.pupil_mask};initial={(s,part):f(base,s) for s in 'LR' for part,f in fn.items()}
r={'source':a.source,'reference_used':False,'scope':'actual projected no-hair aperture/texture masks on source GLB, no target','axes':{}}
ts=time.time()
for k,meta in REGISTRY.items():
 side=meta['group'][-1];part=meta['part'];b=initial[side,part];f=fn[part];tr=[]
 for m in (-1,1):
  d=fields(z.old,z.t,{k:m*meta['max']});v={**z.old,**{n:z.old[n]+x for n,x in d.items()}}
  q=f(z.raster(v,select=sel),side)
  tr.append({'signed_endpoint':m,'iou_with_neutral':iou(b,q),'changed_pixels':int((b^q).sum()),'before_mask_area':int(b.sum()),'after_mask_area':int(q.sum())})
 r['axes'][k]=tr
 if len(r['axes'])%15==0:print(len(r['axes']),time.time()-ts,flush=True)
r['responsive_axes']=sum(any(t['changed_pixels']>0 for t in x) for x in r['axes'].values());r['total_axes']=len(r['axes']);Path(a.out).write_text(json.dumps(r,indent=2));print(r['responsive_axes'],r['total_axes'])
