"""Reference-independent V12 local field audit on an effective GLB fixture."""
import argparse,json
from pathlib import Path
import numpy as np
from portrait_eyes_lips_v12 import REGISTRY,fields
from local_mannequin_v5 import Model,effective
from semantic_face_v6 import check
from anatomical_precision_v4 import aperture,front_z
from dental_surface_v4 import probe
from check_oral_r10 import inspect_meshes

def run(source,report):
    m=Model(source);old={n:effective(m,n) for n in m.mesh}
    if fields(old,m.t,{})!={}:raise ValueError('Zero profile must not change mesh')
    assert fields(old,m.t,{k:0. for k in REGISTRY})=={}
    before={n:v.copy() for n,v in old.items()};results={};fail=[]
    for k,r in REGISTRY.items():
        cases=[]
        for val in (r['min'],r['min']*.5,r['max']*.5,r['max']):
            try:
                ds=fields(old,m.t,{k:val})
                assert ds and any(np.max(np.abs(a))>1e-10 for a in ds.values())
                assert all(a.shape==old[n].shape and np.isfinite(a).all() for n,a in ds.items())
                rr={n:check(n,old[n],old[n]+a,m.t[n]) for n,a in ds.items()}
                # Eye profiles must not touch opposite eye/lashes; lip profiles
                # must not affect any separate mesh (input oral anatomy fixed).
                if k.startswith('v12_eye_'):
                    side=k.split('_')[2]
                    assert all(n=='ContinuousBody' or n.endswith('_'+side) for n in ds)
                    if 'ContinuousBody' in ds:
                        oth=old['ContinuousBody'][:,0]*(1 if side=='L' else -1)<=0
                        assert np.all(ds['ContinuousBody'][oth]==0)
                else:assert set(ds)=={'ContinuousBody'}
                cases.append({'value':val,'area_min':min(a['minimum_area_ratio'] for a in rr.values()),
                              'max_movement_mm':max(a['max_movement_mm'] for a in rr.values()),
                              'reversals':sum(a['reversals'] for a in rr.values()),'ok':True})
            except Exception as e:
                item={'id':k,'value':val,'error':str(e),'ok':False};fail.append(item);cases.append(item)
        results[k]=cases
        print(k,[c.get('area_min',c.get('error')) for c in cases],flush=True)
    # Independent representative combinations; reference image is unnecessary.
    eyes=[]
    for s in ('L','R'):
        for k in ('upper_inner_arc','upper_outer_arc','lower_mid_arc','inner_angle',
                  'outer_taper','inner_extension','upper_margin_roll',
                  'upper_crease','tearbag_roll','iris_oval','pupil_oval','pupil_dx','pupil_dy'):
            eyes.append('v12_eye_'+s+'_'+k)
    lips=['v12_lip_'+k for k in ('cupid_cleft','cupid_peak_L','cupid_peak_R','lower_curve_center',
          'corner_curl_L','corner_curl_R','seam_center_wave','corner_taper_L','corner_taper_R',
          'upper_roll','lower_roll','commissure_depth_L','commissure_depth_R','cupid_border_depth')]
    b=old['ContinuousBody'];bt=m.t['ContinuousBody']
    def opening(a):
        x,l,h=a
        return {'width_mm':float(np.ptp(x)*1000),'height_mm':float(np.max(h-l)*1000),
                'area_mm2':float(np.trapezoid(h-l,x)*1e6)}
    e0={s:opening(aperture(b,bt,old['Eyeball_'+s],m.t['Eyeball_'+s])) for s in ('L','R')}
    # Fixed actual front-ray sample grid, including the preserved oral cavity.
    xx=np.linspace(-.024,.024,161);yy=np.linspace(1.490,1.507,221);xy=np.stack(np.meshgrid(xx,yy),-1).reshape(-1,2)
    vs=[];ts=[];off=0
    for n,w in old.items():
        if '_Tooth_' in n:vs.append(w);ts.append(m.t[n]+off);off+=len(w)
    tooth=front_z(np.concatenate(vs),np.concatenate(ts),xy)
    def mouth_metric(body):
        z=front_z(body,bt,xy);p=float((xx[1]-xx[0])*(yy[1]-yy[0])*1e6)
        return {'opening_mm2':float((z<.105).sum()*p),
            'visible_teeth_mm2':float((np.isfinite(tooth)&(tooth>z+.00005)).sum()*p)}
    om0=mouth_metric(b);combos=[]
    for lab,keys,pitch in [('mixed_positive',eyes+lips,'max'),('mixed_negative',eyes+lips,'min')]:
        # Sampled half-range mixed profile. No assurance of every combination.
        p={k:REGISTRY[k][pitch]*.5 for k in keys}
        row={'name':lab,'profile':p}
        try:
            ds=fields(old,m.t,p);new={n:old[n]+ds.get(n,0.) for n in old}
            rr={n:check(n,old[n],new[n],m.t[n]) for n in ds}
            e1={s:opening(aperture(new['ContinuousBody'],bt,new['Eyeball_'+s],m.t['Eyeball_'+s])) for s in ('L','R')}
            def get(n):return new[n],m.t[n]
            coarse=inspect_meshes(get,m.mesh);exact,rays=probe(get,m.mesh)
            row.update(ok=not(coarse or exact or rays),checks=rr,eyes=e1,oral_metric=mouth_metric(new['ContinuousBody']),
                       oral_protrusions=coarse,exact_protrusions=exact,unresolved_rays=rays)
        except Exception as e:row.update(ok=False,error=str(e))
        combos.append(row);print(lab,row.get('ok'),row.get('eyes'),row.get('oral_metric'),row.get('error'),flush=True)
    unchanged=all(np.array_equal(v,before[n]) for n,v in old.items())
    result={'source':str(source),'reference_images_used':False,'regression_rounds_used':0,
            'registered_axes':len(REGISTRY),'individual_samples':4*len(REGISTRY),'individual_pass':4*len(REGISTRY)-len(fail),
            'failures':fail,'individual':results,'neutral_arrays_unchanged':unchanged,'baseline_eyes':e0,
            'baseline_oral':om0,'mixed_half_range_samples':combos,
            'limitations':['Triangle orientation/area and front sampled contact only, not full 3D self-intersection or animation.',
             'Individual shape fields do not imply all combinations feasible. No visual matching or quality approval.']}
    Path(report).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('report');a=p.parse_args()
    r=run(a.source,a.report);print('summary',r['individual_pass'],r['individual_samples'],r['failures'])
