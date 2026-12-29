"""Independent parameterized lip/vermilion and periocular tint on existing UV.
Geometry and source portrait pixels are not altered.
"""
import argparse,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from local_mannequin_v5 import Model,effective
from face_material_v6 import raster,weight
from anatomical_precision_v4 import aperture
from audit_anatomy_glb_v4 import read
from appearance_materials import srgb_to_linear,linear_to_srgb
from numeric_core import pack
from audit_glb import audit
from complete_face_controls import digest
from semantic_face_v6 import smooth
REGISTRY={'lip_strength':(0,1),'lip_gain_r':(.3,1),'lip_gain_g':(.3,1),'lip_gain_b':(.3,1),'lip_center_y_m':(1.492,1.514),'lip_half_width_m':(.012,.030),'lip_upper_height_m':(.002,.012),'lip_lower_height_m':(.002,.014),'lip_cupid_m':(0,.003),'socket_strength':(0,.5),'socket_width_m':(.001,.005)}
def lip_weight(v,p):
 x,y,z=v.T;w=p['lip_half_width_m'];u=x/w
 # Closed lip region fades to zero at corners, with separate upper/lower shape.
 cap=np.maximum(1-u*u,0)**.57
 seam=p['lip_center_y_m']-.0008*(np.clip(abs(u),0,1)**2)
 cupid=p['lip_cupid_m']*(np.exp(-((u-.27)/.22)**2)+np.exp(-((u+.27)/.22)**2)-.6*np.exp(-(u/.18)**2))
 h=np.where(y>=seam,p['lip_upper_height_m']+cupid,p['lip_lower_height_m'])*cap
 a=abs(y-seam)/np.maximum(h,1e-7)
 return smooth((1.04-a)/.3)*smooth((1-abs(u))/.20)*smooth((z-.118)/.020)
def run(source,profile,output,report):
 if Path(output).exists() or Path(report).exists():raise ValueError('fresh paths required')
 p=json.loads(Path(profile).read_text())
 if set(p)!=set(REGISTRY):raise ValueError('complete material profile required')
 for k,v in p.items():
  lo,hi=REGISTRY[k]
  if not math.isfinite(v) or not lo<=v<=hi:raise ValueError(k)
 m=Model(source);n='ContinuousBody';v=effective(m,n);t=m.t[n];uv=read(m.d,m.b,m.mesh[n]['primitives'][0]['attributes']['TEXCOORD_0'])
 mat=next(x for x in m.d['materials'] if x['name']=='Skin_Atlas')['pbrMetallicRoughness'];i=m.d['textures'][mat['baseColorTexture']['index']]['source'];b=m.d['bufferViews'][m.d['images'][i]['bufferView']];off=b.get('byteOffset',0)
 im=Image.open(io.BytesIO(m.b[off:off+b['byteLength']])).convert('RGB')
 lip=raster(uv,t,lip_weight(v,p),im.size)
 sock=np.zeros(len(v))
 for s in ('L','R'):
  x,lo,hi=aperture(v,t,effective(m,'Eyeball_'+s),m.t['Eyeball_'+s])
  sock=np.maximum(sock,weight(v,x,hi+.0010,p['socket_width_m']))
 sock=raster(uv,t,sock,im.size)
 rgb=srgb_to_linear(np.asarray(im,np.float32)/255.)
 rgb*=1-lip[:,:,None]*p['lip_strength']*(1-np.array([p['lip_gain_'+k] for k in 'rgb']))
 rgb*=1-sock[:,:,None]*p['socket_strength']*np.array([.80,.9,1.])
 out=io.BytesIO();Image.fromarray(np.uint8(np.rint(linear_to_srgb(rgb)*255))).save(out,format='PNG');bb=out.getvalue()
 buf=bytearray(m.b);buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(bb);m.d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(bb)});m.d['images'][i]['bufferView']=len(m.d['bufferViews'])-1
 m.d['extras']['v7_face_material']={'registry':REGISTRY,'profile':p,'approved':False,'source':'anatomical UV field, no portrait pixels'}
 pack(m.d,buf,output);a=audit(output)
 if a['errors']:raise ValueError(str(a['errors']))
 r={'source_sha256':digest(source),'output_sha256':digest(output),'lip_mask_pixels':int((lip>.05).sum()),'socket_mask_pixels':int((sock>.05).sum()),'geometry_changed':False,'profile':p,'structure':a,'approved':False}
 Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for k in ('source','profile','output','report'):a.add_argument(k)
 print(json.dumps(run(**vars(a.parse_args()))))
