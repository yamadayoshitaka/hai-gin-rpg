"""Separate V6 hair master correcting the V5 63-vertex subdivision assumption.
The historical V5 master and IDs remain immutable. V6 IDs replace only hair
controls in a future integrated master, and are executable against neutral GLB.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from local_mannequin_v5 import Model,farthest,base_spec,part_field,validate_value,effective
from semantic_face_v6 import hair_layout,check
from numeric_core import directions,pack
from dense_face_controls_v4 import append_sparse_delta
from audit_glb import audit
from complete_face_controls import digest
AXES='xyz'
VER='physical-hair-v6-27rings'
class HairModel(Model):
 def __init__(self,source):
  super().__init__(source);self.layout={}
  for n,v in self.v.items():
   if not n.startswith('Hair_'):continue
   t=self.t[n];a=hair_layout(v,t)
   if np.any(np.ptp((t%189)//7,1)>1):raise ValueError('Nonadjacent hair rings '+n)
   x=t.ravel();y=t[:,[1,2,0]].ravel();G=coo_matrix((np.ones(len(x)),(x,y)),shape=(len(v),len(v))).tocsr()
   count,ids=connected_components(G,directed=False)
   if count!=len(a) or not np.all(np.bincount(ids)==189) or not np.all(ids.reshape(-1,189)==ids.reshape(-1,189)[:,:1]):raise ValueError('Hair connected component mismatch '+n)
   self.fibers[n]=(a,27,7);self.layout[n]={'physical_strands':count,'vertices_per_strand':189,'rings':27,'vertices_per_ring':7}
def build(source,out,report):
 m=HairModel(source);new={};parts={};trans={};rejected={};attempts={}
 for n,layout in m.layout.items():
  a,rings,width=m.fibers[n];roots=a[:,0].mean(1);centers=farthest(np.unique(roots,axis=0),min(20,len(np.unique(roots,axis=0))))
  nn=cKDTree(centers).query(centers,k=2)[0][:,1]
  parts[n]={'mesh':n,'name_ja':'実毛束','pivot':roots.mean(0).tolist(),'half_extent':np.maximum(np.ptp(m.v[n],axis=0)*.5,.001).tolist(),'kind':'fiber_part'}
  for i,(c,sep) in enumerate(zip(centers,nn)):
   for k,knot in enumerate((.375,.875)):
    for ax in range(3):
     key=f'v6hair.{n}.{i:03}.section{k}.{AXES[ax]}'
     s=base_spec(key,n,n,'実毛束曲線', 'fiber',ax,c,max(sep*1.3,.0005),.003,knot=knot,long_radius=.50);s['version']=VER
     idx,q=m.fields(s)[n]
     for factor in (1.,.5,.25,.125,.0625):
      tests=[m.subset_guard(n,idx,q,factor*v) for v in (-1.,1.,.5,.01)]
      if np.max(abs(q))*factor>1e-7 and all(r>=.32 and rev==0 for r,rev in tests):break
     else:rejected[key]='range failed';continue
     s['range_design_factor']=factor;s['amplitude']*=factor;s['minimum_sample_area_ratio']=min(r for r,_ in tests)
     s['verified_vertex_count']=int(np.count_nonzero(np.linalg.norm(q,axis=1)>1e-7));new[key]=s
  for op,limit,unit in [('translate',.008,'m'),('rotate',5.,'deg'),('scale',.08,'ratio'),('pivot',.008,'m')]:
   for ax in range(3):
    key=f'v6hairpart.{n}.{op}.{AXES[ax]}';rs=[]
    for f in (1.,.5,.25,.125,.0625):
     tests=[]
     for z in (-1.,1.,.5,.01):
      settings={k:np.zeros(3) for k in ('translate','rotate','scale','pivot')};settings[op][ax]=limit*f*z
      try:
       if op=='pivot':
        settings['rotate'][(ax+1)%3]=.5
        origin=part_field(m,parts[n],{**settings,'pivot':np.zeros(3)})
       else:origin=0.
       delta=part_field(m,parts[n],settings)
       chk=check(n,m.v[n],m.v[n]+delta,m.t[n])
       ok=np.max(np.abs(delta-origin))>1e-9;tests.append({'pass':bool(ok),**chk})
      except ValueError as e:tests.append({'pass':False,'reason':str(e)})
     rs.append({'factor':f,'samples':tests})
     if all(x['pass'] for x in tests):break
    passed=all(x['pass'] for x in tests);attempts[key]=rs
    if not passed:rejected[key]='part range failed';continue
    trans[key]={'id':key,'part':n,'operation':op,'axis':ax,'min':-limit*f,'max':limit*f,'default':0.,'unit':unit,'verified':True,'range_design_factor':f,'version':VER}
 d={'version':VER,'parent_sha256':digest(source),'layout':m.layout,'local_shape_controls':new,'part_frames':parts,'part_controls':trans,'rejected':rejected,'historical_ids_not_reused':True,'approved':False}
 Path(out).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
 r={'physical_strands':sum(x['physical_strands'] for x in m.layout.values()),'shape_controls':len(new),'part_controls':len(trans),'rejected':rejected,'min_shape_area_ratio':min(s['minimum_sample_area_ratio'] for s in new.values()),'part_attempts':attempts,'master_sha256':digest(out),'approved':False}
 Path(report).write_text(json.dumps(r,separators=(',',':')));print(json.dumps({k:v for k,v in r.items() if k!='part_attempts'}))
def apply(source,master,profile,out,report):
 if Path(out).exists() or Path(report).exists():raise ValueError('Fresh output required')
 d=json.loads(Path(master).read_text());p=json.loads(Path(profile).read_text())
 if d['version']!=VER or digest(source)!=d['parent_sha256']:raise ValueError('Master source mismatch')
 m=HairModel(source);deltas={n:np.zeros_like(m.v[n]) for n in m.layout};settings={}
 for k,val in p.items():
  if k in d['local_shape_controls']:
   s=d['local_shape_controls'][k];validate_value(k,val,-1.,1.);n=s['mesh'];ix,q=m.fields(s)[n];deltas[n][ix]+=q*val
  else:
   s=d['part_controls'][k];validate_value(k,val,s['min'],s['max']);settings.setdefault(s['part'],{x:np.zeros(3) for x in ('translate','rotate','scale','pivot')})[s['operation']][s['axis']]=val
 for n,s in settings.items():deltas[n]+=part_field(m,d['part_frames'][n],s)
 checks={};buf=bytearray(m.b)
 for n,q in deltas.items():
  if np.max(np.abs(q))<1e-10:continue
  v=effective(m,n);checks[n]=check(n,v,v+q,m.t[n])
  append_sparse_delta(m.d,buf,m.mesh[n],'V6_HAIR_PHYSICAL_PROFILE',q);m.mesh[n]['weights'][-1]=1.
 m.d['extras']['v6_hair_profile']={'version':VER,'profile':p,'master_sha256':digest(master),'approved':False}
 pack(m.d,buf,out);a=audit(out)
 if a['errors']:raise ValueError(str(a['errors']))
 Path(report).write_text(json.dumps({'checks':checks,'structural':a,'approved':False},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);b=sp.add_parser('build');a=sp.add_parser('apply')
 for k in ('source','out','report'):b.add_argument(k)
 for k in ('source','master','profile','out','report'):a.add_argument(k)
 args=vars(p.parse_args());cmd=args.pop('cmd');globals()[cmd](**args)
