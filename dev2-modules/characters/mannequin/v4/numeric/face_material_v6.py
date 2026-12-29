"""Parametric PBR cosmetic shading evaluated on actual anatomical UV surface.
Uses only mannequin geometry / texture, not portrait pixels. Independent from shape.
"""
import argparse,io,json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from local_mannequin_v5 import Model,effective
from audit_anatomy_glb_v4 import read
from anatomical_precision_v4 import aperture
from numeric_core import pack
from complete_face_controls import digest
from audit_glb import audit
from appearance_materials import srgb_to_linear,linear_to_srgb
REGISTRY={'skin_gain_r':(.35,1.),'skin_gain_g':(.35,1.),'skin_gain_b':(.35,1.),'upper_rim_strength':(0.,.88),'lower_rim_strength':(0.,.75),'brow_shadow_strength':(0.,.72),'upper_rim_width_m':(.00045,.0022),'lower_rim_width_m':(.0004,.0018),'brow_shadow_width_m':(.0005,.002)}
def raster(uv,tri,w,size):
 W,H=size;pix=uv*[W-1,H-1];mask=np.zeros((H,W),np.float32)
 for t in tri[np.max(w[tri],axis=1)>.0005]:
  a,b,c=pix[t];u=b-a;v=c-a;den=u[0]*v[1]-u[1]*v[0]
  if abs(den)<1e-8:continue
  lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),[W-1,H-1])
  if np.any(lo>hi):continue
  x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
  dx=x-a[0];dy=y-a[1];s=(dx*v[1]-dy*v[0])/den;r=(u[0]*dy-u[1]*dx)/den
  valid=(s>=-1e-6)&(r>=-1e-6)&(s+r<=1+1e-6)
  val=np.clip(w[t[0]]*(1-s-r)+w[t[1]]*s+w[t[2]]*r,0,1)
  q=mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1];np.maximum(q,np.where(valid,val,0),out=q)
 return gaussian_filter(mask,.65)
def weight(v,x,y,width):
 xx,yy,zz=v.T
 within=(xx>=x[0]-.0006)&(xx<=x[-1]+.0006)&(zz>.105)
 h=np.interp(xx,x,y);w=np.exp(-.5*((yy-h)/width)**2)*within
 return w
def run(source,profile,output,report):
 if Path(output).exists() or Path(report).exists():raise ValueError('Fresh output required')
 c=json.loads(Path(profile).read_text())
 for k,val in c.items():
  lo,hi=REGISTRY[k]
  if not np.isfinite(val) or not lo<=val<=hi:raise ValueError(k)
 m=Model(source);n='ContinuousBody';v=effective(m,n);t=m.t[n];p=m.mesh[n]['primitives'][0];uv=read(m.d,m.b,p['attributes']['TEXCOORD_0']).astype(float)
 up=np.zeros(len(v));low=up.copy();brow=up.copy()
 for s in ('L','R'):
  x,lo,hi=aperture(v,t,effective(m,'Eyeball_'+s),m.t['Eyeball_'+s])
  up=np.maximum(up,weight(v,x,hi,c.get('upper_rim_width_m',.0011)))
  low=np.maximum(low,weight(v,x,lo,c.get('lower_rim_width_m',.0008)))
  b=effective(m,'Eyebrow_'+s).reshape(-1,5,4,3)[:,0].mean(1)
  dist,_=cKDTree(b[:,:2]).query(v[:,:2]);brow=np.maximum(brow,np.exp(-.5*(dist/c.get('brow_shadow_width_m',.0009))**2)*(v[:,2]>.10))
 mat=next(a for a in m.d['materials'] if a['name']=='Skin_Atlas')['pbrMetallicRoughness']
 im_id=m.d['textures'][mat['baseColorTexture']['index']]['source'];view=m.d['bufferViews'][m.d['images'][im_id]['bufferView']]
 off=view.get('byteOffset',0);im=Image.open(io.BytesIO(m.b[off:off+view['byteLength']])).convert('RGB')
 masks=[raster(uv,t,w,im.size) for w in (up,low,brow)]
 strength=[c.get('upper_rim_strength',0.),c.get('lower_rim_strength',0.),c.get('brow_shadow_strength',0.)]
 dark=np.maximum.reduce([a*b for a,b in zip(masks,strength)])
 # Neutral brown shading, separately parameterized. Strongest at actual rim.
 linear=srgb_to_linear(np.asarray(im,np.float32)/255.);linear*=1-dark[:,:,None]*np.array([.92,1.,1.],np.float32)
 rgb=np.uint8(np.rint(linear_to_srgb(linear)*255));b=io.BytesIO();Image.fromarray(rgb).save(b,format='PNG');data=b.getvalue()
 buf=bytearray(m.b);buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(data);idx=len(m.d['bufferViews'])
 m.d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
 m.d['images'][im_id]['bufferView']=idx;m.d['images'][im_id]['mimeType']='image/png'
 vals=np.array(mat.get('baseColorFactor',[1.,1.,1.,1.]));vals[:3]*=[c.get('skin_gain_'+k,1.) for k in 'rgb'];mat['baseColorFactor']=vals.tolist()
 m.d['extras']['v6_face_material']={'registry':REGISTRY,'profile':c,'source':'procedural anatomy UV, no portrait pixels','approved':False}
 pack(m.d,buf,output);a=audit(output)
 if a['errors']:raise ValueError(str(a['errors']))
 r={'source_sha256':digest(source),'output_sha256':digest(output),'profile':c,'mask_pixels':[int((x>.05).sum()) for x in masks],'geometry_changed':False,'audit':a,'approved':False}
 Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('source','profile','output','report'):p.add_argument(k)
 a=p.parse_args();print(json.dumps(run(a.source,a.profile,a.output,a.report)))
