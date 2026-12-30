"""Append-only V13 generic local numerical overlay, compatible with prior stages."""
import argparse,json,math
from pathlib import Path
import numpy as np
from portrait_profile_v12 import STAGES as OLD_STAGES, Geometry as BaseGeometry,guard,sha
from audit_anatomy_glb_v4 import glb
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack
from audit_glb import audit
from local_mannequin_v5 import Model,effective
import portrait_eyes_v13 as eye13
import portrait_hair_v13 as hair13
STAGES={**OLD_STAGES,'eye13':eye13,'hair13':hair13}
def registry():
    q={}
    for stage,m in STAGES.items():
        for k,r in m.REGISTRY.items():
            lo,hi=r.get('minimum',r.get('min')),r.get('maximum',r.get('max'))
            assert lo<=0<=hi
            q[stage+':'+k]={**r,'stage':stage,'native_id':k,'minimum':lo,'maximum':hi,'default':0.}
    return q
def validate(profile):
    reg=registry();out={}
    for k,v in profile.items():
        if k not in reg or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not reg[k]['minimum']<=v<=reg[k]['maximum']:raise ValueError('Invalid V13 axis '+str(k))
        if v:out[k]=float(v)
    return out
class Geometry(BaseGeometry):
    def fields(self,p):
        p=validate(p);ds={}
        for stage,m in STAGES.items():
            q={k.split(':',1)[1]:v for k,v in p.items() if k.startswith(stage+':')}
            if not q:continue
            # New stages bind to previously moved real geometry; do not duplicate
            # lash updates against a stale skin surface.
            old={**self.old,**{n:self.old[n]+d for n,d in ds.items()}}
            f=m.fields(old,self.t,q)
            for n,d in f.items():
                if n not in self.old or d.shape!=self.old[n].shape or not np.isfinite(d).all():raise ValueError('Invalid field '+n)
                ds[n]=ds.get(n,0.)+d
        return ds
    def export(self,profile,dst,receipt):
        dst,receipt=Path(dst),Path(receipt)
        if dst.exists() or receipt.exists() or self.source.resolve()==dst.resolve():raise ValueError('Fresh output required')
        initial=sha(self.source);p=validate(profile);ds=self.fields(p);qc=guard(self.old,self.t,ds)
        d,b=glb(self.source);buf=bytearray(b);meshes={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
        for n in qc:
            append_sparse_delta(d,buf,meshes[n],'v13_character_numeric_profile_delta',ds[n]);meshes[n]['weights'][-1]=1.
        d.setdefault('extras',{})['v13_profile']={'purpose':'generic numeric incremental profile','source_sha256':initial,'values':p,'approved':False}
        pack(d,buf,dst)
        a=audit(dst);new,nb=glb(dst);old,ob=glb(self.source)
        if a['errors'] or nb[:len(ob)]!=ob or sha(self.source)!=initial:raise ValueError('Bad export or changed source')
        assert new['nodes']==old['nodes'] and new['skins']==old['skins']
        for x,y in zip(old['meshes'],new['meshes']):
            assert x['primitives'][0]['attributes']==y['primitives'][0]['attributes'] and x['primitives'][0]['indices']==y['primitives'][0]['indices']
            assert x.get('weights',[])==y.get('weights',[])[:len(x.get('weights',[]))]
            assert x['primitives'][0].get('targets',[])==y['primitives'][0].get('targets',[])[:len(x['primitives'][0].get('targets',[]))]
        re=Model(dst);err=max(float(np.max(abs(effective(re,n)-(self.old[n]+ds.get(n,0.))))) for n in self.old)
        if err>2e-7:raise ValueError('Round-trip mismatch')
        report={'source_sha256':initial,'output_sha256':sha(dst),'profile':p,'geometry':qc,'structure':a,'max_reload_abs_error_m':err,'legacy_buffers_skin_uv_targets_preserved':True,'approved':False}
        receipt.write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('profile');a.add_argument('output');a.add_argument('receipt');x=a.parse_args()
    print(json.dumps(Geometry(x.source).export(json.loads(Path(x.profile).read_text()),x.output,x.receipt)))
