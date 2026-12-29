"""Read back stored sparse POSITION morphs from actual editable GLB.

Measures read-back precision and eye corner convergence relative to intrinsic
neutral geometry. Projection vertex displacement is not visibility or likeness.
"""
import argparse,json
from pathlib import Path
import numpy as np
from neutral_v8_bindings import anchored_neutral,PREFIX,verify_field
from local_precision_v8 import REGISTRY,projected_response
from audit_anatomy_glb_v4 import glb,read
from anatomical_precision_v4 import aperture
from complete_face_controls import digest

def run(source,editable,report):
    if Path(report).exists():raise ValueError('Fresh report required')
    f=anchored_neutral(source);doc,b=glb(editable)
    schema=doc['extras']['v4_numeric_schema']['controls']
    meshes={n['name']:doc['meshes'][n['mesh']] for n in doc['nodes'] if 'mesh' in n}
    results={}
    for k,r in REGISTRY.items():
        spec=schema[PREFIX+k]
        checks={};maximum=0.
        for sign,v in [(-1,r['minimum']),(1,r['maximum'])]:
            expected=f.fields({k:v});actual={}
            for n in spec['nodes']:
                m=meshes[n];i=m['extras']['targetNames'].index(spec['targets'][int(sign>0)])
                assert m['weights'][i]==0.
                d=read(doc,b,m['primitives'][0]['targets'][i]['POSITION']).astype(float)
                e=float(np.max(np.abs(d-expected[n])))
                maximum=max(e,maximum);actual[n]=d
                assert e<5e-9,(k,n,e)
            # Re-read based on actual serialized data, not merely input arrays.
            checks[str(sign)]=verify_field(f,k,actual)
            checks[str(sign)]['vertex_response_mm']={view:max(projected_response(d)[view] for d in actual.values()) for view in ('front','oblique','side','back')}
            if '.eye.' in k and k.endswith('_taper'):
                s=k[0];x,l,h=f.aps[s];t=(x-x[0])/np.ptp(x)
                inner=k.endswith('inner_taper')
                left=(inner==(s=='L'))
                band=(t>=.08)&(t<=.28) if left else (t>=.72)&(t<=.92)
                xx,ll,hh=aperture(f.old['ContinuousBody']+actual['ContinuousBody'],f.bt,f.old['Eyeball_'+s],f.m.t['Eyeball_'+s])
                h0=h-l
                # Fixed X band from neutral; heights at the same positions.
                h1=np.interp(x,xx,hh-ll,left=0,right=0)
                checks[str(sign)]['corner_mean_opening_mm']={'neutral':float(h0[band].mean()*1000),'deformed':float(h1[band].mean()*1000),
                    'side':s,'band':'inner' if inner else 'outer'}
        results[k]={'max_abs_stored_delta_error_m':maximum,'endpoints':checks}
    directional={}
    for k,v in results.items():
        if k.endswith(('inner_taper','outer_taper')):
            minus=v['endpoints']['-1']['corner_mean_opening_mm'];plus=v['endpoints']['1']['corner_mean_opening_mm']
            directional[k]={'negative_mm':minus['deformed'],'neutral_mm':minus['neutral'],'positive_mm':plus['deformed'],
                'positive_converges':plus['deformed']<plus['neutral'],'negative_opens':minus['deformed']>minus['neutral']}
    result={'source_sha256':digest(source),'editable_sha256':digest(editable),'axes':len(results),'serialized_endpoints':2*len(results),
       'max_abs_stored_delta_error_m':max(v['max_abs_stored_delta_error_m'] for v in results.values()),
       'corners':directional,'checks':results,'reference_images_used':False,'approved':False,
       'scope':'GLB sparse morph readback and mesh aperture; no occlusion-aware multi-view Jacobian or image regression'}
    Path(report).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','editable','report'):p.add_argument(k)
    a=p.parse_args();r=run(**vars(a));print(json.dumps({k:r[k] for k in ('axes','serialized_endpoints','max_abs_stored_delta_error_m','corners')},indent=2))
