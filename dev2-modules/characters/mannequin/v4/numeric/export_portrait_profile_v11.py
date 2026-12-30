"""Replay a V11 character profile on compatible *editable* V10 GLB, without a portrait.
Keeps every old glTF stream, morph weight, skin, UV, material and bone; appends
only a sparse numeric profile morph. The user/optimizer supplies observations
separately. Never overwrites a source.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb
from local_mannequin_v5 import Model,effective
from dense_face_controls_v4 import append_sparse_delta
from audit_glb import audit
from numeric_core import directions,pack
import portrait_eyes_lips_v11 as eye
import portrait_nose_brows_v11 as nb
import portrait_hair_v11 as hair
MODULES={'eye_lip':eye,'nose_brow':nb,'hair':hair}
def registry():
    regs={}
    for st,mod in MODULES.items():
        for k,r in mod.REGISTRY.items():
            if k in regs:raise ValueError('Duplicate '+k)
            regs[k]={**r,'minimum':r.get('minimum',r.get('min')),'maximum':r.get('maximum',r.get('max')),'stage':st}
    return regs
def validate(profile):
    regs=registry();p={}
    for k,v in profile.items():
        r=regs.get(k)
        if r is None or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r['minimum']<=v<=r['maximum']:raise ValueError('Invalid character control '+str(k))
        p[k]=float(v)
    return p
def fields(old,t,profile):
    p=validate(profile);out={}
    for st,mod in MODULES.items():
        for n,a in mod.fields(old,t,{k:v for k,v in p.items() if k in mod.REGISTRY}).items():
            if n not in old or a.shape!=old[n].shape or not np.isfinite(a).all():raise ValueError('Invalid field '+n)
            out[n]=out.get(n,0)+a
    return out
def guard(old,t,ds):
    res={}
    for n,d in ds.items():
        if not np.any(abs(d)>1e-10):continue
        a,x=directions(t[n],old[n]);b,y=directions(t[n],old[n]+d);use=x>5e-11
        rat=float(np.min(y[use]/x[use])) if use.any() else 1.;rev=int(np.sum(np.sum(a[use]*b[use],axis=1)<0))
        if rat<.32 or rev:raise ValueError(f'Geometry rejection {n}: {rat}/{rev}')
        res[n]={'min_area_ratio':rat,'reversals':rev}
    return res
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def export(source,profile,output,receipt):
    source,output,receipt=map(Path,(source,output,receipt));start=digest(source)
    if output.exists() or receipt.exists() or source.resolve()==output.resolve():raise ValueError('Use fresh output paths')
    p=validate(profile);m=Model(source);old={n:effective(m,n) for n in m.mesh};ds=fields(old,m.t,p);qc=guard(old,m.t,ds);buf=bytearray(m.b)
    for n in qc:
        append_sparse_delta(m.d,buf,m.mesh[n],'v11_character_profile_delta',ds[n]);m.mesh[n]['weights'][-1]=1.
    m.d.setdefault('extras',{})['portrait_profile_v11']={'purpose':'character_specific_profile_not_common','neutral_source_sha256':start,'values':p,'approved':False,'depth_inferred':False}
    pack(m.d,buf,output);a=audit(output)
    if a['errors'] or digest(source)!=start:raise ValueError('Export failure')
    d,b=glb(output);original,ob=glb(source)
    assert b[:len(ob)]==ob and d['skins']==original['skins'] and d['nodes']==original['nodes']
    for i,(before,after) in enumerate(zip(original['meshes'],d['meshes'])):
        assert before['primitives'][0]['attributes']==after['primitives'][0]['attributes']
        assert before['primitives'][0]['indices']==after['primitives'][0]['indices']
        assert before.get('weights',[])==after.get('weights',[])[:len(before.get('weights',[]))]
        assert before['primitives'][0].get('targets',[])==after['primitives'][0].get('targets',[])[:len(before['primitives'][0].get('targets',[]))]
    result={'source_sha256':start,'output_sha256':digest(output),'profile':p,'old_binary_prefix_identical':True,'legacy_mesh_targets_and_weights_preserved':True,'structural':a,'geometry':qc,'approved':False,'source_photo_used':False}
    receipt.write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('profile');ap.add_argument('output');ap.add_argument('receipt');a=ap.parse_args()
    p=json.loads(Path(a.profile).read_text());p=p.get('values',p);r=export(a.source,p,a.output,a.receipt);print(json.dumps(r['structural']))
