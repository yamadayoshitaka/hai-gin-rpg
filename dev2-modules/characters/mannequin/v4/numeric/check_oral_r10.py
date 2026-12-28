"""Front exterior surfacing probe for a fitted GLB; not full 3D collision certification."""
import sys,json
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
def inspect(path):
 d,b=glb(path);m={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
 def mesh(n):
  x=m[n];p=x['primitives'][0];v=read(d,b,p['attributes']['POSITION']).astype(float);ns=x.get('extras',{}).get('targetNames',[])
  for i,w in enumerate(x.get('weights',[])):
   if w:v+=w*read(d,b,p['targets'][i]['POSITION'])
  return v,read(d,b,p['indices']).reshape(-1,3)
 return inspect_meshes(mesh,m)
def inspect_meshes(mesh,m):
 v,t=mesh('ContinuousBody');tr=v[t];step=.00035;xmin=-.065;ymin=1.455;W=373;H=230;depth=np.full((H,W),-np.inf)
 def pix(a):return np.column_stack(((a[:,0]-xmin)/step,(a[:,1]-ymin)/step))
 # only triangles overlapping oral box
 for a in tr[(tr[:,:,0].min(1)<xmin+W*step)&(tr[:,:,0].max(1)>xmin)&(tr[:,:,1].min(1)<ymin+H*step)&(tr[:,:,1].max(1)>ymin)&(tr[:,:,2].max(1)>.06)]:
  q=pix(a);lo=np.maximum(np.floor(q.min(0)).astype(int),0);hi=np.minimum(np.ceil(q.max(0)).astype(int),[W-1,H-1]);u=q[1]-q[0];vv=q[2]-q[0];det=u[0]*vv[1]-u[1]*vv[0]
  if abs(det)<1e-9 or np.any(hi<lo):continue
  xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));dx=xx-q[0,0];dy=yy-q[0,1];s=(dx*vv[1]-dy*vv[0])/det;r=(u[0]*dy-u[1]*dx)/det;valid=(s>=0)&(r>=0)&(s+r<=1)
  z=a[0,2]+s*(a[1,2]-a[0,2])+r*(a[2,2]-a[0,2]);depth[yy[valid],xx[valid]]=np.maximum(depth[yy[valid],xx[valid]],z[valid])
 exterior={}
 for n in m:
  if '_Tooth_' not in n:continue
  p,_=mesh(n);xy=np.round(pix(p)).astype(int);good=(xy[:,0]>=0)&(xy[:,0]<W)&(xy[:,1]>=0)&(xy[:,1]<H)
  pp=p[good];xx,yy=xy[good].T;gap=pp[:,2]-depth[yy,xx]
  # Neutral seam region ignored; probe lateral cheeks and upper/lower lip exteriors only.
  keep=(abs(pp[:,0])>.022)| (pp[:,1]<1.494)|(pp[:,1]>1.513)
  bad=(gap>.0008)&keep&np.isfinite(gap)
  if np.any(bad):exterior[n]={'count':int(bad.sum()),'max_protrusion_mm':float(1000*gap[bad].max()),'mean_x_mm':float(1000*pp[bad,0].mean()),'mean_y_m':float(pp[bad,1].mean())}
 return exterior
if __name__=='__main__':print(json.dumps(inspect(sys.argv[1]),indent=2))
