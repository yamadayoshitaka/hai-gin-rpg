"""Versioned reusable V12 character shaping; never modifies the common source.
All named numerical axes are partitioned by stage, including legacy V11 axes.
No portrait, fit, or optimization is accepted here. Geometry and texture paths
are separable; hidden depth is never inferred from front-image controls.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from audit_anatomy_glb_v4 import glb
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import directions,pack
from audit_glb import audit
import portrait_eyes_lips_v11 as eye11
import portrait_nose_brows_v11 as nose11
import portrait_eyes_lips_v12 as eye12
import portrait_face_outline_v12 as face12
import portrait_hair_v12 as hair12
from portrait_material_v12 import REGISTRY as MATERIAL
STAGES={'eye11':eye11,'nose11':nose11,'eye12':eye12,'face12':face12,'hair12':hair12}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def registry():
    entries={}
    for stage,m in STAGES.items():
        for name,r in m.REGISTRY.items():
            a,b=r.get('minimum',r.get('min')),r.get('maximum',r.get('max'))
            if not a<=0<=b:raise ValueError(name)
            entries[stage+':'+name]={**r,'stage':stage,'native_id':name,'minimum':a,'maximum':b,'default':0.0}
    return entries
def validate(profile):
    spec=registry();p={}
    for k,v in profile.items():
        r=spec.get(k)
        if r is None or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r['minimum']<=v<=r['maximum']:raise ValueError('Invalid geometry control '+str(k))
        if v:p[k]=float(v)
    return p
def aggregate(old,t,profile):
    p=validate(profile);ds={}
    for stage,m in STAGES.items():
        values={k.split(':',1)[1]:v for k,v in p.items() if k.startswith(stage+':')}
        if not values:continue
        # All head fields are absolute signed deltas from the protected input.
        # Hair clearance sees the already-modified real skin, never the reference photo.
        vertices=old if stage!='hair12' else {**old,**{n:old[n]+d for n,d in ds.items()}}
        q=m.fields(vertices,t,values)
        for n,d in q.items():
            if n not in old or d.shape!=old[n].shape or not np.isfinite(d).all():raise ValueError('Invalid shape field '+n)
            ds[n]=ds.get(n,0.)+d
    return ds
def guard(old,t,ds):
    qc={}
    for n,d in ds.items():
        if np.max(abs(d))<1e-10:continue
        a,x=directions(t[n],old[n]);b,y=directions(t[n],old[n]+d);ok=x>5e-11
        ratio=float(np.min(y[ok]/x[ok])) if ok.any() else 1.;rev=int(np.count_nonzero((a[ok]*b[ok]).sum(1)<0))
        if ratio<.32 or rev:raise ValueError(f'Unsafe mesh {n}, area {ratio:.5f}, reversals {rev}')
        qc[n]={'min_area_ratio':ratio,'reversals':rev,'max_displacement_mm':float(np.linalg.norm(d,axis=1).max()*1000)}
    return qc
class Geometry:
    def __init__(self,source):
        self.source=Path(source);self.model=Model(source);self.old={n:effective(self.model,n) for n in self.model.mesh};self.t=self.model.t
    def fields(self,p):return aggregate(self.old,self.t,p)
    def deform(self,p):
        ds=self.fields(p);return {**self.old,**{n:self.old[n]+d for n,d in ds.items()}}
    def export(self,profile,dst,receipt):
        dst,receipt=Path(dst),Path(receipt)
        if dst.exists() or receipt.exists() or self.source.resolve()==dst.resolve():raise ValueError('Use fresh destinations')
        initial=sha(self.source);p=validate(profile);ds=self.fields(p);qc=guard(self.old,self.t,ds)
        d,b=glb(self.source);buf=bytearray(b);meshes={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
        for n in qc:
            append_sparse_delta(d,buf,meshes[n],'v12_character_numeric_profile_delta',ds[n]);meshes[n]['weights'][-1]=1.
        d.setdefault('extras',{})['v12_profile']={'purpose':'generic numeric character profile, source immutable','source_sha256':initial,'values':p,'approved':False}
        pack(d,buf,dst)
        a=audit(dst);new,nb=glb(dst);old,ob=glb(self.source)
        if a['errors'] or nb[:len(ob)]!=ob or sha(self.source)!=initial:raise ValueError('Invalid export or source changed')
        assert new['nodes']==old['nodes'] and new['skins']==old['skins']
        for x,y in zip(old['meshes'],new['meshes']):
            assert x['primitives'][0]['attributes']==y['primitives'][0]['attributes'] and x['primitives'][0]['indices']==y['primitives'][0]['indices']
            assert x.get('weights',[])==y.get('weights',[])[:len(x.get('weights',[]))]
            assert x['primitives'][0].get('targets',[])==y['primitives'][0].get('targets',[])[:len(x['primitives'][0].get('targets',[]))]
        re=Model(dst);err=max(float(np.max(abs(effective(re,n)-(self.old[n]+ds.get(n,0.))))) for n in self.old)
        if err>2e-7:raise ValueError('Effective profile round-trip mismatch')
        result={'source_sha256':initial,'output_sha256':sha(dst),'profile':p,'geometry':qc,'structure':a,'max_reload_abs_error_m':err,'legacy_buffers_skin_uv_targets_preserved':True,'approved':False,'reference_used':False}
        receipt.write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('profile');ap.add_argument('output');ap.add_argument('receipt');a=ap.parse_args();p=json.loads(Path(a.profile).read_text());p=p.get('values',p);print(json.dumps(Geometry(a.source).export(p,a.output,a.receipt)))
