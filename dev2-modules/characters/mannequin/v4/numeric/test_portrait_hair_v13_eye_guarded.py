"""Reference-free actual-GLB V13 hair-eye separation test."""
import argparse,json
from pathlib import Path
import numpy as np
from portrait_hair_v13_eye_guarded import fields,cutoff,lock_gate,anatomy
from portrait_profile_v12 import Geometry,guard,sha
from portrait_projection_v11 import Projector
from portrait_fit_v12 import collision_audit
from semantic_face_v6 import hair_layout

PROFILES={
 'bias':{'R.bias_x_m':.012,'L.bias_x_m':-.008},
 'local_inward':{**{f'R.edge_x_{i:02d}_m':.012 for i in range(2,8)},**{f'L.edge_x_{i:02d}_m':-.006 for i in range(2,8)}},
 'upper_inward':{**{f'R.edge_x_{i:02d}_m':.018 for i in range(4,11)},**{f'L.edge_x_{i:02d}_m':-.012 for i in range(4,11)}},
 'upper_outward':{**{f'R.edge_x_{i:02d}_m':-.012 for i in range(4,11)},**{f'L.edge_x_{i:02d}_m':.012 for i in range(4,11)}},
}
def probe(path,root,tag):
 g=Geometry(path);old=g.old;t=g.t;pj=Projector(path);lo,hi,ipd=anatomy(old)
 x=pj.center[0];bb=pj.project(np.array([[x-.8*ipd,hi-.01,.0],[x+.8*ipd,lo+.010,0.]]))
 x0,y0=map(int,np.floor(bb[0,:2]));x1,y1=map(int,np.ceil(bb[1,:2]))
 roi=np.zeros((768,768),bool);roi[max(y0,0):min(y1+1,768),max(x0,0):min(x1+1,768)]=1
 buf=pj.raster();ff=pj.forehead_mask(buf,roi);m={s:pj.eye_mask(buf,s) for s in 'LR'}
 first=sha(path)
 data={'fixture':str(path),'fixture_sha256':first,'eye_y_lock_m':cutoff(old),'original_image_used':False,
       'forehead_pixels_baseline':int(ff.sum()),'profiles':{}}
 for k,p in PROFILES.items():
  rr={'profile':p}
  try:
   ds=fields(old,t,p);rr['geometry']=guard(old,t,ds)
   v={**old,**{n:old[n]+d for n,d in ds.items()}}
   for n,d in ds.items():
    a=hair_layout(old[n],t[n]);gate=lock_gate(a,cutoff(old));assert np.max(abs(d.reshape(a.shape)[gate<=1e-12]))<1e-10
   buf=pj.raster(v);rr['eye_xor_pixels']={s:int(np.sum(m[s]^pj.eye_mask(buf,s))) for s in 'LR'}
   fm=pj.forehead_mask(buf,roi);rr['forehead_pixels']=int(fm.sum());rr['forehead_area_pct_change']=100*(int(fm.sum())/max(1,int(ff.sum()))-1)
   ok,bc=collision_audit(g,v,root,tag+'_'+k);rr['bvh']=bc;rr['pass']=ok and not any(rr['eye_xor_pixels'].values())
  except (ValueError,AssertionError) as ex:rr['pass']=False;rr['rejected']=str(ex)
  data['profiles'][k]=rr
 assert sha(path)==first,'Source changed'
 return data

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',action='append',required=True);ap.add_argument('--output',required=True)
 a=ap.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
 receipt={str(i):probe(p,out,str(i)) for i,p in enumerate(a.source)}
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
