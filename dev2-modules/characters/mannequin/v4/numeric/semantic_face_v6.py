"""Coherent semantic surface fields on V5: face proportions, linked oral geometry,
follicle-anchored fringe and independent material controls. Portrait pixels are
never added to the mesh or texture. The input GLB is protected; output is a
fixed evaluated profile. The registry defines parameter units and explicit bounds.
"""
import argparse,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from local_mannequin_v5 import Model,effective
from audit_anatomy_glb_v4 import read
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack,directions
from audit_glb import audit
from complete_face_controls import digest
from check_oral_r10 import inspect_meshes
from anatomical_precision_v4 import reframe
KNOTS=np.array([1.38,1.43,1.46,1.485,1.502,1.523,1.54,1.558,1.58])
REGISTRY={
 'chin_lift_m':(-.012,.014,'m'),'lower_jaw_lift_m':(-.010,.012,'m'),
 'lip_height_m':(-.010,.010,'m'),'nose_height_m':(-.009,.009,'m'),
 'midface_lift_m':(-.006,.006,'m'),'jaw_taper':(-.15,.15,'ratio'),
 'fringe_R_sweep_m':(-.025,.025,'m'),'fringe_L_sweep_m':(-.025,.025,'m'),
 'fringe_R_drop_m':(-.025,.025,'m'),'fringe_L_drop_m':(-.025,.025,'m'),
 'fringe_R_forward_m':(-.009,.009,'m'),'fringe_L_forward_m':(-.009,.009,'m'),
 'skin_gain_r':(.35,1.,'linear_gain'),'skin_gain_g':(.35,1.,'linear_gain'),'skin_gain_b':(.35,1.,'linear_gain'),
 'hair_gain':(.5,1.,'linear_gain'),'brow_gain':(.4,1.,'linear_gain'),
}
def smooth(x):
 z=np.clip(x,0,1);return z*z*(3-2*z)
def face_field(v,c):
 x,y,z=v.T
 a=np.array([0.,0.,c.get('chin_lift_m',0),c.get('lower_jaw_lift_m',0),c.get('lip_height_m',0),c.get('nose_height_m',0),c.get('midface_lift_m',0),0.,0.])
 yy=np.clip(y,KNOTS[0],KNOTS[-1]);dy=PchipInterpolator(KNOTS,a)(yy)
 # Fade to the sides and back, but use full displacement on the facial envelope.
 depth=smooth((z-.025)/.065)
 width=1.-smooth((np.abs(x)-.055)/.040)
 wt=depth*width
 tapered=smooth((y-1.435)/.035)*(1-smooth((y-1.495)/.057))
 out=np.zeros_like(v);out[:,1]=dy*wt
 out[:,0]=-x*c.get('jaw_taper',0.)*tapered*wt
 return out
def legacy_delta(m,values):
 d={n:np.zeros_like(v) for n,v in m.v.items()}
 controls=m.d['extras']['v4_numeric_schema']['controls']
 for k,val in values.items():
  s=controls[k]
  if s['type']!='morph' or not s['min']<=val<=s['max'] or not math.isfinite(val):raise ValueError(k)
  # Values here are additional signed offsets from zero; reject a nonzero legacy binding.
  for n in s['nodes']:
   mesh=m.mesh[n];names=mesh['extras']['targetNames'];p=mesh['primitives'][0]
   ids=[names.index(t) for t in s['targets']]
   if any(abs(mesh['weights'][i])>1e-9 for i in ids):raise ValueError('legacy channel already active '+k)
   i=ids[1 if val>=0 else 0]
   d[n]+=abs(val)*read(m.d,m.b,p['targets'][i]['POSITION'])
 return d
def hair_layout(v,t):
 # Validate the actual connected 27-ring, seven-vertex strand topology.
 if len(v)%189 or np.any(np.ptp(t//189,axis=1)):raise ValueError("Unverified physical hair strand topology")
 return v.reshape(-1,27,7,3)
def hair_delta(v,side,c,t):
 a=hair_layout(v,t);center=a.mean(2);root=center[:,0];old=center[:,-1]-root
 length=np.linalg.norm(old,axis=1);median=np.median(length)
 if median<1e-5 or np.any(length<1e-6):raise ValueError("Degenerate hair chord")
 # A coherent, strand-length-normalized root-pivot transformation avoids
 # kinks where the old centerline has short or folded terminal segments.
 # Root center remains fixed; entire cross-section rotates together.
 shift=np.array([c.get('fringe_'+side+'_sweep_m',0.),-c.get('fringe_'+side+'_drop_m',0.),c.get('fringe_'+side+'_forward_m',0.)])
 target=old+length[:,None]/median*shift
 new_length=np.linalg.norm(target,axis=1);u=old/length[:,None];w=target/new_length[:,None]
 axis=np.cross(u,w);sin=np.linalg.norm(axis,axis=1);cos=np.sum(u*w,axis=1)
 angle=np.arctan2(sin,cos)
 if np.any(angle>np.deg2rad(55)) or np.any(new_length/length<.55):raise ValueError("Strand root-pivot range exceeded")
 from scipy.spatial.transform import Rotation
 rv=axis/np.maximum(sin[:,None],1e-12)*angle[:,None]
 R=Rotation.from_rotvec(rv).as_matrix()
 q=root[:,None,None,:]+np.einsum("fij,frkj->frki",R,a-root[:,None,None,:])*(new_length/length)[:,None,None,None]
 return q.reshape(v.shape)-v
def check(n,v,q,t):
 cr,ar=directions(t,v);nc,na=directions(t,q);ok=ar>5e-11
 ratio=float(np.min(na[ok]/ar[ok])) if ok.any() else 1.
 rev=int(np.sum(np.sum(cr[ok]*nc[ok],axis=1)<0))
 if ratio<.32 or rev:raise ValueError(f'Combined geometry rejected {n} ratio={ratio} reversals={rev}')
 return {'minimum_area_ratio':ratio,'reversals':rev,'max_movement_mm':float(np.linalg.norm(q-v,axis=1).max()*1000)}
def run(source,profile,output,report):
 if Path(output).exists() or Path(report).exists():raise ValueError('Fresh output required')
 p=json.loads(Path(profile).read_text());c=p.get('semantic',{});lv=p.get('legacy',{})
 for k,val in c.items():
  lo,hi,unit=REGISTRY[k]
  if not math.isfinite(val) or not lo<=val<=hi:raise ValueError('Out of bounds '+k)
 m=Model(source);old={n:effective(m,n) for n in m.mesh};d=legacy_delta(m,lv)
 row_translation={}
 for row in ("Upper_Tooth_","Lower_Tooth_"):
  row_points=np.concatenate([v for n,v in old.items() if n.startswith(row)])
  row_translation[row]=face_field(row_points,c).mean(0)
 for n,v in old.items():
  q=v+d[n]
  if n=='ContinuousBody' or n=='Tongue':
   d[n]+=face_field(q,c)
  elif "_Tooth_" in n:
   d[n]+=row_translation[next(k for k in row_translation if n.startswith(k))]
  elif n.startswith(('Hair_','Eyebrow_','Lashes_')):
   if n.startswith("Hair_"):
    a=hair_layout(q,m.t[n]);rings,width=27,7
   else:a,rings,width=m.fibers[n]
   # Move each attached root coherently with the face surface warp alone.
   roots=q.reshape(-1,rings,width,3)[:,0].mean(1)
   d[n]+=np.repeat(face_field(roots,c),rings*width,axis=0)
  if n in ('Hair_R9_fringe_L','Hair_R9_fringe_R'):
   d[n]+=hair_delta(v+d[n],n[-1],c,m.t[n])
 checks={};new={}
 for n,v in old.items():
  if np.max(np.abs(d[n]))<1e-10:continue
  new[n]=v+d[n];checks[n]=check(n,v,new[n],m.t[n])
 # Rigid posterior dental-row clearance, never delete or deform teeth.
 from dental_surface_v4 import probe
 mesh=lambda n:(new.get(n,old[n]),m.t[n])
 coarse_before=inspect_meshes(mesh,m.mesh);exact_before,holes=probe(mesh,m.mesh)
 if holes:raise ValueError('Unresolved exact oral rays '+str(holes))
 clearance={}
 for n,v in coarse_before.items():
  row=next(k for k in row_translation if n.startswith(k))
  clearance[row]=max(clearance.get(row,0.),v['max_protrusion_mm']*.001+.00018)
 for n,v in exact_before.items():
  row=next(k for k in row_translation if n.startswith(k))
  clearance[row]=max(clearance.get(row,0.),v['max_protrusion_m']+.00018)
 if any(x>.0025 for x in clearance.values()):raise ValueError("Dental row clearance limit "+str(clearance))
 for row,shift in clearance.items():
  for n in old:
   if n.startswith(row):
    d[n][:,2]-=shift;new[n]=old[n]+d[n];checks[n]=check(n,old[n],new[n],m.t[n])
 oral=inspect_meshes(mesh,m.mesh);exact,holes=probe(mesh,m.mesh)
 if oral or exact or holes:raise ValueError('Oral exterior rejected after rigid row clearance '+str((oral,exact,holes)))
 buf=bytearray(m.b)
 for n,q in new.items():
  mesh=m.mesh[n];name='V6_SEMANTIC_PROFILE'
  if name in mesh.get('extras',{}).get('targetNames',[]):raise ValueError('Profile already applied')
  append_sparse_delta(m.d,buf,mesh,name,d[n]);mesh['weights'][-1]=1.
 # Separate material layer. Linear baseColorFactor multiplies stored texture.
 material={}
 for name,keys in [('Skin_Atlas',[f'skin_gain_{k}' for k in 'rgb']),('Hair_R9_FiberPBR',['hair_gain']*3),('Brow_Hair',['brow_gain']*3)]:
  if not any(k in c for k in keys):continue
  a=next(x for x in m.d['materials'] if x['name']==name)['pbrMetallicRoughness']
  vals=np.array(a.get('baseColorFactor',[1.,1.,1.,1.]));vals[:3]*=[c.get(k,1.) for k in keys]
  a['baseColorFactor']=vals.tolist();material[name]=vals.tolist()
 m.d['extras']['v6_semantic_profile']={'registry':REGISTRY,'profile':p,'approved':False}
 pack(m.d,buf,output);structure=audit(output)
 if structure['errors']:raise ValueError(str(structure['errors']))
 r={'source_sha256':digest(source),'output_sha256':digest(output),'profile':p,'checks':checks,'oral_probe':oral,'exact_oral_probe':{'protrusions':exact,'unresolved_rays':holes},'dental_posterior_clearance_m':clearance,'rigid_dental_row_translation_m':{k:v.tolist() for k,v in row_translation.items()},'material':material,'structure':structure,'approved':False}
 Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('source','profile','output','report'):p.add_argument(k)
 a=p.parse_args();r=run(a.source,a.profile,a.output,a.report);print(json.dumps({'checks':r['checks'],'oral':r['oral_probe']}))
