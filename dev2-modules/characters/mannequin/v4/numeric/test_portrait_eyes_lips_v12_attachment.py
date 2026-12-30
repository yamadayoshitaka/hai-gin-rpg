"""Material triangle attachment and textured cap independence certificate.

Uses only existing model fixtures and arbitrary synthetic signed profiles.
No portrait input, no optimizer or new GLB output.
"""
import argparse,json
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from portrait_eyes_lips_v12 import REGISTRY,fields,_lash_binding,_normal_rotation
from anatomical_precision_v4 import front_z

def run(source,profile_receipt,report):
    m=Model(source);old={n:effective(m,n) for n in m.mesh}
    recipe=json.loads(Path(profile_receipt).read_text())
    b=old['ContinuousBody'];bt=m.t['ContinuousBody']
    lash={n:v for n,v in old.items() if n.startswith('Lashes_')}
    baseline={}
    for n,v in lash.items():
        ids,w=_lash_binding(old,m.t,n)
        assert np.all(w>=-1e-12) and np.allclose(w.sum(1),1.,rtol=0,atol=1e-12)
        cp=np.einsum('ij,ijk->ik',w,b[ids]);roots=v.reshape(-1,6,4,3)[:,0].mean(1)
        off=roots-cp;gap=np.linalg.norm(off,axis=1)
        baseline[n]={'strands':len(gap),'offset_max_mm':float(gap.max()*1000),
                     'offset_median_mm':float(np.median(gap)*1000),
                     'outside_half_mm':int(np.sum(gap>.0005))}
    combos={}
    for c in recipe['mixed_half_range_samples']:
        ds=fields(old,m.t,c['profile']);new={n:v+ds.get(n,0.) for n,v in old.items()}
        rows={}
        for n,v in lash.items():
            ids,w=_lash_binding(old,m.t,n);tri=b[ids];tq=new['ContinuousBody'][ids]
            cp=np.einsum('ij,ijk->ik',w,tri);cq=np.einsum('ij,ijk->ik',w,tq)
            R=_normal_rotation(tri,tq)
            a=v.reshape(-1,6,4,3);q=new[n].reshape(-1,6,4,3)
            expected=cq[:,None,None,:]+np.einsum('fij,frkj->frki',R,a-cp[:,None,None,:])
            err=float(np.max(np.linalg.norm(q-expected,axis=-1)))
            old_offset=np.linalg.norm(a[:,0].mean(1)-cp,axis=1)
            new_offset=np.linalg.norm(q[:,0].mean(1)-cq,axis=1)
            dist_error=float(np.max(abs(old_offset-new_offset)))
            old_len=np.linalg.norm(np.diff(a.mean(2),axis=1),axis=2)
            new_len=np.linalg.norm(np.diff(q.mean(2),axis=1),axis=2)
            len_error=float(np.max(np.abs(old_len-new_len)))
            tri_offset_error=float(np.max(np.linalg.norm(q[:,0].mean(1)-(cq+np.einsum('fij,fj->fi',R,a[:,0].mean(1)-cp)),axis=1)))
            assert err<1e-10 and dist_error<1e-11 and len_error<1e-11 and tri_offset_error<1e-10
            # Front ray remains a secondary diagnostic only: an exact nearest
            # triangle material anchor may lie on the aperture edge.
            center=q.mean(2);z=front_z(new['ContinuousBody'],bt,center.reshape(-1,3)[:,:2]).reshape(center.shape[:2])
            rows[n]={'strands':len(q),'rigid_material_transform_max_error_m':err,
                 'root_offset_distance_max_error_m':dist_error,'strand_centerline_length_max_error_m':len_error,
                 'root_sigma_material_max_error_m':tri_offset_error,
                 'roots_front_skin_ray_count':int(np.sum(z[:,0]>.105)),
                 'nonroot_centers_front_visible_fraction':float(np.mean(center[:,1:,2]>=z[:,1:]))}
        combos[c['name']]=rows;print(c['name'],rows,flush=True)
    cap={}
    for s in ('L','R'):
        n='Eyeball_'+s;x={}
        for k in ('iris_oval','pupil_oval','pupil_dx','pupil_dy'):
            key='v12_eye_'+s+'_'+k;d=fields(old,m.t,{key:REGISTRY[key]['max']})[n]
            ir=float(np.max(np.linalg.norm(d[256:276],axis=1)));pu=float(np.max(np.linalg.norm(d[200:220],axis=1)))
            if k=='iris_oval':assert ir>1e-5 and pu<1e-12
            else:assert ir<1e-12 and pu>1e-5
            x[k]={'iris_boundary_max_mm':ir*1000,'pupil_boundary_max_mm':pu*1000,
                  'pupil_center_mm':(d[226]*1000).tolist()}
        cap[s]=x
    result={'source':str(source),'reference_images_used':False,'regression_rounds_used':0,'baseline_lash_bindings':baseline,
       'simultaneous_profile_lash_material_errors':combos,'cap_response':cap,
       'limitations':['Material coordinate preserves original root surface offset; prior offsets are reported, not silently eliminated.',
           'Front-ray sample is not full 3D lash contact certification.','No portrait fitting or quality approval.']}
    Path(report).write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('profile_receipt');a.add_argument('report');p=a.parse_args()
    r=run(p.source,p.profile_receipt,p.report);print('baseline',r['baseline_lash_bindings'],'cap',r['cap_response'],flush=True)
