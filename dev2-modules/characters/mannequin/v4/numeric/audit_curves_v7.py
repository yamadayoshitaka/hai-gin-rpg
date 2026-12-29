"""Endpoint safety audit of V7 curve parameter catalogue at one declared source.
Compound-only select/spread controls require an explicit bend. No range shrinking.
"""
import json,sys
from pathlib import Path
import numpy as np
from semantic_curves_v7 import REGISTRY,face_delta,fringe_delta
from local_mannequin_v5 import Model,effective
from anatomical_precision_v4 import aperture
from semantic_face_v6 import check
from complete_face_controls import digest
def audit(source,out):
 m=Model(source);v={n:effective(m,n) for n in m.mesh};b=v['ContinuousBody'];t=m.t['ContinuousBody']
 aps={s:aperture(b,t,v['Eyeball_'+s],m.t['Eyeball_'+s]) for s in ('L','R')}
 result={}
 for k,d in REGISTRY.items():
  values=list(dict.fromkeys([d['min'],d['max'],(d['min']+d['max'])/2,d['max']*.01]))
  compound=k.endswith('.spread') or k.endswith('.select_inner')
  base={k.split('.')[0]+'.bend_y':-.004} if compound else {}
  if d['group'].startswith('fringe'):
   n='Hair_R9_fringe_'+k.split('.')[0];f=lambda p:fringe_delta(v[n],m.t[n],k.split('.')[0],p)
  else:n='ContinuousBody';f=lambda p:face_delta(b,p,aps)
  origin=f(base);rows=[]
  for x in values:
   try:
    delta=f({**base,k:x});c=check(n,v[n],v[n]+delta,m.t[n]);movement=float(np.max(np.linalg.norm(delta-origin,axis=1)))
    rows.append({'value':x,'passed':bool(x==0 or movement>1e-9),**c,'response_m':movement})
   except ValueError as e:rows.append({'value':x,'passed':False,'reason':str(e)})
  result[k]={'compound_only':compound,'samples':rows,'passed':all(x['passed'] for x in rows)}
 r={'source_sha256':digest(source),'controls':len(result),'passed':sum(x['passed'] for x in result.values()),'failed':[k for k,x in result.items() if not x['passed']],'scope':'single control local triangle checks at source; compound controls explicit supplementary bend; not full interference or image convergence','result':result}
 Path(out).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 r=audit(*sys.argv[1:]);print(json.dumps({k:v for k,v in r.items() if k!='result'}))
