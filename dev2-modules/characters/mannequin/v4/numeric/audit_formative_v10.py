"""Independent cross-stage audit of final V10 effective geometry against V9.
Triangle orientation is a local relative check, not a global intersection test.
"""
import argparse, json
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from semantic_face_v6 import check
from check_oral_r10 import inspect_meshes
from dental_surface_v4 import probe
from audit_anatomy_glb_v4 import glb,read
from anatomical_precision_v4 import aperture
from audit_glb import audit
from complete_face_controls import digest
from local_precision_v8 import Scalp
from semantic_face_v6 import hair_layout
from hair_formative_v10 import sections
from eye_lip_formative_v10 import mouth_opening,oral_visibility

def run(source,candidate,report):
    if Path(report).exists():raise ValueError('Fresh required')
    a,b=Model(source),Model(candidate);old={n:effective(a,n) for n in a.mesh};new={n:effective(b,n) for n in b.mesh}
    if set(a.mesh)!=set(b.mesh) or a.d['nodes']!=b.d['nodes'] or a.d['skins']!=b.d['skins']:
        raise ValueError('Mesh identity / bones / nodes changed')
    if bytes(b.b[:len(a.b)])!=bytes(a.b):raise ValueError('Original binary changed')
    assert a.d['extras']['v4_numeric_schema']==b.d['extras']['v4_numeric_schema']
    results={};retained=0
    for n in a.mesh:
        x,y=a.mesh[n],b.mesh[n];p,q=x['primitives'][0],y['primitives'][0]
        assert p['attributes']==q['attributes'] and p['indices']==q['indices']
        oldtargets=p.get('targets',[]);newtargets=q.get('targets',[])
        assert oldtargets==newtargets[:len(oldtargets)]
        assert x.get('extras',{}).get('targetNames',[])==y.get('extras',{}).get('targetNames',[])[:len(oldtargets)]
        retained+=len(oldtargets)
        if np.max(np.abs(new[n]-old[n]))>1e-9:
            results[n]=check(n,old[n],new[n],b.t[n])
    oral=lambda n:(new[n],b.t[n]);visible=inspect_meshes(oral,b.mesh);exact,holes=probe(oral,b.mesh)
    if visible or exact or holes:raise ValueError('Oral contact violation '+str((visible,exact,holes)))
    hair={}
    for label,m,positions in [('before',a,old),('after',b,new)]:
        scalp=Scalp(positions['ContinuousBody'],m.t['ContinuousBody']);gaps=[];ratios=[]
        for n in m.mesh:
            if not n.startswith('Hair_'):continue
            t=hair_layout(positions[n],m.t[n]);c,d,s,vt=sections(t)
            root=c[:,0];q=scalp.nearest(root)
            gaps.extend(np.linalg.norm(root-q,axis=1)*1000);ratios.extend((s[:,:,0]/np.maximum(s[:,:,1],1e-12)).ravel())
        hair[label]={'strands':len(gaps),'maximum_root_gap_mm':float(max(gaps)),'root_gap_mean_mm':float(np.mean(gaps)),
                     'cross_section_width_thickness_gt_8':int(np.count_nonzero(np.array(ratios)>8))}
    eye={}
    for side in ('L','R'):
        data={}
        for label,m,positions in [('before',a,old),('after',b,new)]:
            x,lo,hi=aperture(positions['ContinuousBody'],m.t['ContinuousBody'],positions['Eyeball_'+side],m.t['Eyeball_'+side]);u=(x-x[0])/np.ptp(x)
            data[label]={'width_mm':float(np.ptp(x)*1000),'height_mm':float(np.max(hi-lo)*1000),
                'left_end_mm':float(np.mean((hi-lo)[(u>.08)&(u<.22)])*1000),
                'right_end_mm':float(np.mean((hi-lo)[(u>.78)&(u<.92)])*1000)}
        eye[side]=data
    mouth_grid=mouth_opening(old['ContinuousBody'],a.t['ContinuousBody'])[3:5]
    tooth_projection={'before':oral_visibility(old['ContinuousBody'],a.t['ContinuousBody'],old,a,mouth_grid),'after':oral_visibility(new['ContinuousBody'],b.t['ContinuousBody'],new,b,mouth_grid)}
    r={'source_sha256':digest(source),'candidate_sha256':digest(candidate),'old_morph_slots_retained':retained,
       'old_binary_prefix_identical':True,'skin_and_node_identical':True,'indices_and_attributes_identical':True,
       'changed_meshes':results,'min_area_ratio':min(v['minimum_area_ratio'] for v in results.values()),
       'reversals':sum(v['reversals'] for v in results.values()),'oral_exterior':{'coarse':visible,'exact':exact,'unresolved':holes},
       'hair':hair,'eye':eye,'tooth_projection':tooth_projection,'structure':audit(candidate),'reference_images_used':False,'approved':False,
       'limits':['No full global intersection or animation test','Preserved topology, locally reconstructed sections only','No original portrait likeness metric']}
    Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','candidate','report'):p.add_argument(k)
    r=run(**vars(p.parse_args()));print(json.dumps({k:r[k] for k in ('min_area_ratio','reversals','hair','eye','structure')},indent=2))
