"""Reference-independent curve controls evaluated on a V6 GLB.
Compact support face fields, root-fixed physical strands, separate PBR stage.
No portrait pixels are used; sampled safety is not full collision certification.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from semantic_face_v6 import check,hair_layout,smooth
from anatomical_precision_v4 import aperture,front_z,reframe
from dental_surface_v4 import probe
from check_oral_r10 import inspect_meshes
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack
from complete_face_controls import digest
from audit_glb import audit
REGISTRY={}
def add(k,lo,hi,group,unit='m',observable='front_xy_candidate'):
 REGISTRY[k]={'id':k,'min':lo,'max':hi,'default':0.,'step':(hi-lo)/20,'group':group,'unit':unit,'observable':observable,'regression':'master_enumerated','safety':'reject_unsafe_combined'}
for s in ('L','R'):
 for k,lo,hi in [('upper_close',-.002,.0025),('lower_close',-.0015,.002),('outer_lift',-.0015,.0015),('inner_lift',-.0015,.0015)]:
  add(f'{s}.{k}',lo,hi,'eye_'+s)
 for k,lo,hi in [('bend_x',-.025,.025),('bend_y',-.025,.025),('bend_z',-.012,.025),('tip_x',-.018,.018),('tip_y',-.02,.02),('tip_z',-.01,.02),('spread',-.8,.8),('select_inner',0.,1.)]:
  add(f'{s}.{k}',lo,hi,'fringe_'+s,'ratio' if k in ('spread','select_inner') else 'm','depth_requires_multiview' if k.endswith('_z') else 'front_xy_candidate')
add('bridge_raise',-.003,.004,'nose',observable='depth_requires_multiview')
add('bridge_width',-.25,.25,'nose','ratio')
add('tip_raise',-.002,.002,'nose',observable='depth_requires_multiview')
add('lip_projection',-.002,.002,'mouth',observable='depth_requires_multiview')
add('lip_upper_lift',-.0015,.0015,'mouth')
add('lip_lower_lift',-.0015,.0015,'mouth')
# Explicit registration-range correction after failing initial endpoint audit.
# Runtime requests are rejected, never silently clamped.
for k,lo,hi in [('L.bend_y',-.006,.016),('L.tip_y',-.020,.014),('R.bend_y',-.013,.025)]:
 REGISTRY[k].update(min=lo,max=hi,step=(hi-lo)/20,range_revision='V7 sampled endpoint redesign')
def compact(a):return np.maximum(1-a*a,0)**3
def eye_delta(v,ap,side,p):
 x,y,z=v.T;xx,lo,hi=ap;u=(x-xx[0])/np.ptp(xx);t=np.clip(u,0,1)
 l=np.interp(x,xx,lo);h=np.interp(x,xx,hi);mid=(l+h)*.5
 across=smooth((u+.14)/.14)*smooth((1.14-u)/.14)
 front=smooth((z-.105)/.018)
 arc=np.sin(np.pi*t)**1.5
 dy=-p.get(side+'.upper_close',0)*compact((y-h)/.005)*arc+p.get(side+'.lower_close',0)*compact((y-l)/.005)*arc
 outer=1 if side=='L' else 0
 for k,c in [('outer_lift',outer),('inner_lift',1-outer)]:
  dy+=p.get(side+'.'+k,0)*compact((u-c)/.28)*compact((y-mid)/.009)
 q=np.zeros_like(v);q[:,1]=dy*across*front
 return q
def face_delta(v,p,aps):
 x,y,z=v.T;d=sum((eye_delta(v,a,s,p) for s,a in aps.items()),np.zeros_like(v))
 f=smooth((z-.108)/.027)
 g=compact(x/.014)*compact((y-1.555)/.024)*f
 d[:,2]+=p.get('bridge_raise',0)*g
 d[:,0]+=p.get('bridge_width',0)*x*g
 d[:,2]+=p.get('tip_raise',0)*compact(x/.016)*compact((y-1.537)/.010)*f
 g=compact(x/.030)*compact((y-1.502)/.018)*f
 d[:,2]+=p.get('lip_projection',0)*g
 d[:,1]+=p.get('lip_upper_lift',0)*compact(x/.030)*compact((y-1.506)/.008)*f
 d[:,1]+=p.get('lip_lower_lift',0)*compact(x/.030)*compact((y-1.495)/.008)*f
 return d
def fringe_delta(v,tris,s,p):
 a=hair_layout(v,tris);old=a.mean(2);t=np.linspace(0,1,27)
 root=old[:,0];end=old[:,-1];span=max(np.ptp(end[:,0]),.001)
 variation=(end[:,0]-np.median(end[:,0]))/span
 w=1.+p.get(s+'.spread',0)*variation
 select=p.get(s+'.select_inner',0.);inner=(end[:,0] if s=='R' else -end[:,0]);rank=(inner-inner.min())/max(np.ptp(inner),.001)
 w*=1-select+select*smooth(rank)
 # Smooth centerline displacement zero position and derivative at follicle.
 bend=(np.sin(np.pi*t)**2);tail=smooth(t)
 B=np.array([p.get(s+'.bend_'+k,0) for k in 'xyz']);T=np.array([p.get(s+'.tip_'+k,0) for k in 'xyz'])
 new=old+w[:,None,None]*(bend[None,:,None]*B+tail[None,:,None]*T)
 q=reframe(a,new);q[:,0]=a[:,0] # exactly preserve follicle ring
 return q.reshape(v.shape)-v
def run(source,profile,output,report):
 if Path(output).exists() or Path(report).exists():raise ValueError('fresh paths required')
 p=json.loads(Path(profile).read_text())
 for k,v in p.items():
  a=REGISTRY[k]
  if not math.isfinite(v) or not a['min']<=v<=a['max']:raise ValueError('out of bounds '+k)
 m=Model(source);old={n:effective(m,n) for n in m.mesh};body=old['ContinuousBody'];bt=m.t['ContinuousBody']
 aps={s:aperture(body,bt,old['Eyeball_'+s],m.t['Eyeball_'+s]) for s in ('L','R')}
 ds={'ContinuousBody':face_delta(body,p,aps)}
 for n,v in old.items():
  if n.startswith('Lashes_'):
   s=n[-1];a=v.reshape(-1,6,4,3);r=a[:,0].mean(1)
   ds[n]=np.repeat(eye_delta(r,aps[s],s,p),24,axis=0)
  if n in ('Hair_R9_fringe_L','Hair_R9_fringe_R'):ds[n]=fringe_delta(v,m.t[n],n[-1],p)
 q={n:old[n]+d for n,d in ds.items() if np.max(np.abs(d))>1e-10}
 checks={n:check(n,old[n],v,m.t[n]) for n,v in q.items()}
 get=lambda n:(q.get(n,old[n]),m.t[n])
 oral=inspect_meshes(get,m.mesh);exact,holes=probe(get,m.mesh)
 if oral or exact or holes:raise ValueError('oral clearance rejected '+str((oral,exact,holes)))
 aps2={s:aperture(q.get('ContinuousBody',body),bt,old['Eyeball_'+s],m.t['Eyeball_'+s]) for s in ('L','R')}
 eyes={s:{'old_max_mm':float(np.max(aps[s][2]-aps[s][1])*1000),'new_max_mm':float(np.max(aps2[s][2]-aps2[s][1])*1000),'old_integral_mm2':float(np.trapezoid(aps[s][2]-aps[s][1],aps[s][0])*1e6),'new_integral_mm2':float(np.trapezoid(aps2[s][2]-aps2[s][1],aps2[s][0])*1e6)} for s in aps}
 roots={n:float(np.max(np.abs(ds[n].reshape(-1,27,7,3)[:,0]))) for n in q if n.startswith('Hair_')}
 if any(roots.values()):raise ValueError('hair follicle moved')
 buf=bytearray(m.b)
 for n in q:
  append_sparse_delta(m.d,buf,m.mesh[n],'V7_CURVE_PROFILE',ds[n]);m.mesh[n]['weights'][-1]=1.
 m.d['extras']['v7_curves']={'registry':REGISTRY,'profile':p,'approved':False}
 pack(m.d,buf,output);a=audit(output)
 if a['errors']:raise ValueError(str(a['errors']))
 d={'source_sha256':digest(source),'output_sha256':digest(output),'profile':p,'checks':checks,'opening':eyes,'hair_root_max_delta_m':roots,'oral_protrusions':oral,'exact_oral_protrusions':exact,'unresolved_rays':holes,'structure':a,'approved':False}
 Path(report).write_text(json.dumps(d,indent=2));return d
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for k in ('source','profile','output','report'):a.add_argument(k)
 print(json.dumps(run(**vars(a.parse_args()))))
