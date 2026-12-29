"""Merge verified V5 non-hair controls with corrected V6 physical hair controls.
Old hair IDs are retained as historical data but cannot silently actuate the
different physical topology. Active IDs are discoverable from the master.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
from local_mannequin_v5 import effective,part_field,validate_value
from hair_controls_v6 import HairModel
from semantic_face_v6 import check
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack
from complete_face_controls import digest
from audit_glb import audit
from check_oral_r10 import inspect_meshes
from dental_surface_v4 import probe
VER='unified-local-v7'
def build(v5,hair,out,report):
 if Path(out).exists() or Path(report).exists():raise ValueError('fresh destinations required')
 a=json.loads(Path(v5).read_text());b=json.loads(Path(hair).read_text())
 if a['parent_sha256']!=b['parent_sha256']:raise ValueError('different neutral source')
 archived={};active={};frames=dict(a['part_frames'])
 frames.update(b['part_frames'])
 for k,v in a['local_shape_controls'].items():
  if v['mesh'].startswith('Hair_'):archived[k]={**v,'status':'historical_incorrect_strand_layout','replacement_namespace':'v6hair'}
  else:active[k]={**v,'route':'local_shape','min':v['minimum'],'max':v['maximum']}
 for k,v in a['part_controls'].items():
  if v['part'].startswith('Hair_'):archived[k]={**v,'status':'historical_incorrect_strand_layout','replacement_namespace':'v6hairpart'}
  elif v.get('verified') is not False:active[k]={**v,'route':'part'}
  else:archived[k]={**v,'status':'unverified_range'}
 for k,v in b['local_shape_controls'].items():active[k]={**v,'route':'local_shape','min':v['minimum'],'max':v['maximum']}
 for k,v in b['part_controls'].items():active[k]={**v,'route':'part','group':v['part'],'observable':'projected_candidate' if v['operation']!='pivot' and ((v['operation']=='rotate' and v['axis']==2) or (v['operation']!='rotate' and v['axis']!=2)) else 'requires_multiview_or_companion_transform'}
 if set(active)&set(archived):raise ValueError('active/archive overlap')
 d={'version':VER,'parent_sha256':a['parent_sha256'],'controls':active,'part_frames':frames,'historical_controls':archived,'legacy_schema_count':a['legacy_shape_and_texture_controls'],'legacy_status':'separate existing route; not certified by this merge','approved':False}
 Path(out).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
 r={'active_local':sum(x['route']=='local_shape' for x in active.values()),'active_part':sum(x['route']=='part' for x in active.values()),'historical_controls':len(archived),'active_without_dispatch':sum(x['route'] not in ('local_shape','part') for x in active.values()),'legacy_count_separate':d['legacy_schema_count'],'master_sha256':digest(out),'approved':False}
 Path(report).write_text(json.dumps(r,indent=2));return r
def candidate_ids(master,groups=None,front_only=False):
 for k,v in master['controls'].items():
  if groups and v.get('group',v.get('part')) not in groups:continue
  if front_only and v.get('observable') not in ('front_xy_candidate','projected_candidate'):continue
  yield k
def apply(base,neutral,master,profile,out,report):
 if Path(out).exists() or Path(report).exists():raise ValueError('fresh destinations required')
 spec=json.loads(Path(master).read_text());values=json.loads(Path(profile).read_text())
 if spec['version']!=VER or digest(neutral)!=spec['parent_sha256']:raise ValueError('master source mismatch')
 n=HairModel(neutral);m=HairModel(base)
 if set(m.mesh)!=set(n.mesh):raise ValueError('mesh mismatch')
 for k in n.mesh:
  if not np.array_equal(n.t[k],m.t[k]) or len(n.v[k])!=len(m.v[k]):raise ValueError('topology mismatch '+k)
 ds={k:np.zeros_like(v) for k,v in m.v.items()};settings={}
 for k,v in values.items():
  s=spec['controls'][k];validate_value(k,v,s['min'],s['max'])
  if s['route']=='local_shape':
   for mesh,(ix,q) in n.fields(s).items():ds[mesh][ix]+=q*v
  elif s['route']=='part':
   settings.setdefault(s['part'],{op:np.zeros(3) for op in ('translate','rotate','scale','pivot')})[s['operation']][s['axis']]=v
  else:raise ValueError('no dispatch '+k)
 for k,s in settings.items():
  p=spec['part_frames'][k];ds[p['mesh']]+=part_field(n,p,s)
 # Actual connected 189-vertex hair follicles follow the body, not old 63-vertex pseudo-strands.
 bd=ds['ContinuousBody']
 if np.any(bd):
  for k,(a,rings,width) in n.fibers.items():
   roots=a[:,0].mean(1);dist,ix=n.tree['ContinuousBody'].query(roots,k=4);w=1/np.maximum(dist,1e-6)**2;w/=w.sum(1,keepdims=True)
   move=(bd[ix]*w[:,:,None]).sum(1);ds[k]+=np.repeat(move,rings*width,axis=0)
 old={k:effective(m,k) for k in m.mesh};new={k:old[k]+q for k,q in ds.items() if np.max(np.abs(q))>1e-10}
 checks={k:check(k,old[k],q,m.t[k]) for k,q in new.items()}
 get=lambda k:(new.get(k,old[k]),m.t[k])
 oral=inspect_meshes(get,m.mesh);exact,holes=probe(get,m.mesh)
 if oral or exact or holes:raise ValueError('oral guard '+str((oral,exact,holes)))
 buf=bytearray(m.b)
 for k in new:
  if 'V7_UNIFIED_LOCAL_PROFILE' in m.mesh[k].get('extras',{}).get('targetNames',[]):raise ValueError('duplicate profile')
  append_sparse_delta(m.d,buf,m.mesh[k],'V7_UNIFIED_LOCAL_PROFILE',ds[k]);m.mesh[k]['weights'][-1]=1.
 m.d['extras']['v7_unified_local']={'master_sha256':digest(master),'values':values,'approved':False}
 pack(m.d,buf,out);a=audit(out)
 if a['errors']:raise ValueError(str(a['errors']))
 r={'checks':checks,'profile':values,'oral':oral,'exact_oral':exact,'unresolved_rays':holes,'structure':a,'approved':False}
 Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
 for cmd,keys in [('build',('v5','hair','out','report')),('apply',('base','neutral','master','profile','out','report'))]:
  sub=sp.add_parser(cmd)
  for k in keys:sub.add_argument(k)
 v=vars(p.parse_args());cmd=v.pop('cmd');print(json.dumps(globals()[cmd](**v)))
