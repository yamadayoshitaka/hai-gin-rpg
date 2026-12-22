"""Reconcile neighboring height samples at a shared border; fail on incompatible cells."""
import json, math
def validate(t):
 h=t['heightsM'];assert len(h)>=2 and len(h[0])>=2 and all(len(r)==len(h[0]) for r in h)
 assert all(math.isfinite(x) for r in h for x in r)
 assert all(x>0 for x in t['cellSizeM'])
 return h
def connect(a,b,direction):
 import copy
 a,b=copy.deepcopy(a),copy.deepcopy(b);x,y=validate(a),validate(b)
 if a['cellSizeM']!=b['cellSizeM']:raise ValueError('cell spacing mismatch')
 if direction=='east':
  if len(x)!=len(y):raise ValueError('north/south sample count mismatch')
  for ra,rb in zip(x,y):ra[-1]=rb[0]=round((ra[-1]+rb[0])/2,4)
 elif direction=='north':
  if len(x[0])!=len(y[0]):raise ValueError('east/west sample count mismatch')
  edge=[round((m+n)/2,4) for m,n in zip(x[-1],y[0])];x[-1]=edge.copy();y[0]=edge.copy()
 else:raise ValueError('direction must be east or north')
 return a,b
if __name__=='__main__':
 a={'heightsM':[[0,.1],[.2,.3]],'cellSizeM':[1,1]};b={'heightsM':[[.25,.4],[.5,.6]],'cellSizeM':[1,1]}
 x,y=connect(a,b,'east');assert [r[-1] for r in x['heightsM']]==[r[0] for r in y['heightsM']]
 x,y=connect(a,b,'north');assert x['heightsM'][-1]==y['heightsM'][0];assert a['heightsM'][0][1]==.1
 print('terrain seam integration unit tests pass')
