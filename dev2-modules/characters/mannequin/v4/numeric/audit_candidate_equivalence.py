import sys,json,hashlib
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
def verify(files):
    (d,b),(e,c)=map(glb,files)
    m1={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n};m2={n['name']:e['meshes'][n['mesh']] for n in e['nodes'] if 'mesh' in n}
    assert set(m1)==set(m2)
    def effective(doc,buf,m,p,attr):
     q=read(doc,buf,p['attributes'][attr]).astype(float)
     for j,w in enumerate(m.get('weights',[])):
      if w and attr in p['targets'][j]:q+=w*read(doc,buf,p['targets'][j][attr])
     return q
    count=0;maxerr=0
    for n,m in m1.items():
     mm=m2[n];assert len(m['primitives'])==len(mm['primitives'])
     for p,pp in zip(m['primitives'],mm['primitives']):
      assert p.get('material')==pp.get('material') and p.get('mode')==pp.get('mode')
      assert np.array_equal(read(d,b,p['indices']),read(e,c,pp['indices']))
      assert p['attributes'].keys()==pp['attributes'].keys()
      for k in p['attributes']:
       u,v=read(d,b,p['attributes'][k]),read(e,c,pp['attributes'][k])
       assert np.array_equal(u,v),(n,k)
       if k in ('POSITION','NORMAL','TANGENT'):
        u,v=effective(d,b,m,p,k),effective(e,c,mm,pp,k)
        maxerr=max(maxerr,float(np.max(np.abs(u-v))))
        assert np.array_equal(u,v),(n,k,'effective')
       count+=1
    def tex(doc,buf):
     result=[]
     for i in doc['images']:
      v=doc['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);result.append(hashlib.sha256(buf[o:o+v['byteLength']]).hexdigest())
     return result
    assert tex(d,b)==tex(e,c) and d['materials']==e['materials'] and d['textures']==e['textures']
    assert d['nodes']==e['nodes']
    for s,t in zip(d['skins'],e['skins']):
     assert s['joints']==t['joints'] and np.array_equal(read(d,b,s['inverseBindMatrices']),read(e,c,t['inverseBindMatrices']))
    r={'passed':True,'mesh_count':len(m1),'effective_position_normal_tangent_max_abs_error':maxerr,'matching_base_attribute_streams':count,'matching_image_hashes':len(tex(d,b)),'materials_textures_indices_nodes_skin_match':True,'source_candidates':[hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files],'scope':'effective base/active morph geometry and material equivalence at tested profile, not future morph endpoint equivalence'}
    return r

if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();p.add_argument("before");p.add_argument("after");p.add_argument("report",type=Path);a=p.parse_args()
 if a.report.exists() or a.report.resolve() in (Path(a.before).resolve(),Path(a.after).resolve()):raise ValueError("Use separate report")
 a.report.write_text(json.dumps(verify([a.before,a.after]),indent=2))
