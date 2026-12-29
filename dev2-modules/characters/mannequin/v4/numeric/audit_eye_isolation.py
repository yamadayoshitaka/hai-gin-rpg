import sys,json,hashlib
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
keys=['globe_L_offset_x','globe_L_offset_z','globe_R_offset_x','globe_R_offset_z']
def audit(path):
 d,b=glb(path);defs=d['extras']['v4_numeric_schema']['controls'];meshes={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n};report={}
 for key in keys:
  a=defs[key];side=key.split('_')[1];eyem=meshes['Eyeball_'+side];eyep=eyem['primitives'][0];eye=read(d,b,eyep['attributes']['POSITION']);c=(eye.min(0)+eye.max(0))/2
  oral=[];far=[];opposite=[];globe=[];controlled=[]
  for n in a['nodes']:
   m=meshes[n];p=m['primitives'][0];names=m['extras']['targetNames'];q=read(d,b,p['attributes']['POSITION']);ds=[read(d,b,p['targets'][names.index(t)]['POSITION']) for t in a['targets']]
   mx=max(float(np.linalg.norm(x,axis=1).max()) for x in ds)
   if 'Tooth' in n or n=='Tongue':oral.append(mx)
   if n=='ContinuousBody':
    r=np.linalg.norm(q-c,axis=1);far.extend(float(np.linalg.norm(x[r>=.030],axis=1).max()) for x in ds)
    opposite.extend(float(np.linalg.norm(x[q[:,0]*({'L':1,'R':-1}[side])<-.003],axis=1).max()) for x in ds)
   if n=='Eyeball_'+side:globe=[float(np.linalg.norm(x,axis=1).max()) for x in ds]
   controlled.append(n)
  report[key]={'oral_mesh_max_mm':max(oral,default=0)*1000,'body_outside_30mm_max_mm':max(far,default=0)*1000,'contralateral_body_max_mm':max(opposite,default=0)*1000,'eyeball_endpoint_motion_mm':[z*1000 for z in globe],'nodes':controlled}
 return report
def verify(before,after):
 old,new=map(audit,(before,after))
 passed=all(r["oral_mesh_max_mm"]==r["body_outside_30mm_max_mm"]==r["contralateral_body_max_mm"]==0 and min(r["eyeball_endpoint_motion_mm"])>1 for r in new.values())
 return {"before":old,"after":new,"passed":passed,
         "scope":"four eye translation controls at endpoints; not all possible facial axes"}

if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();p.add_argument("before");p.add_argument("after");p.add_argument("report",type=Path);a=p.parse_args()
 if a.report.exists() or a.report.resolve() in (Path(a.before).resolve(),Path(a.after).resolve()):raise ValueError("Use separate output")
 r=verify(a.before,a.after)
 a.report.write_text(json.dumps(r,indent=2))
 if not r["passed"]:raise SystemExit(1)
