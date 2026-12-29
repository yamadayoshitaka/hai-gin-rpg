"""Install V8 controls as editable, normalized glTF morph pairs on Dense V4.
Preserve all existing streams and schema; preserve the separate physical V8
API. No reference image, optimization, or regression allocation is involved.
"""
import argparse, copy, json
from pathlib import Path
import numpy as np
from local_precision_v8 import FormativeModel, REGISTRY, projected_response
from local_mannequin_v5 import PARENT
from dense_face_controls_v4 import append_sparse_delta, ANCHORS
from anatomical_precision_v4 import aperture
from audit_anatomy_glb_v4 import glb, read
from audit_glb import audit
from complete_face_controls import digest
from numeric_core import pack
from semantic_face_v6 import check
from dental_surface_v4 import probe
from check_oral_r10 import inspect_meshes

PREFIX='v8norm.'
def group_name(key):
    if '.eye.' in key or '.tearbag.' in key:return '目'
    if '.mouth.' in key:return '口'
    if '.brow.' in key:return '眉'
    if '.hairline.' in key:return '髪'
    return '鼻'

def anchored_neutral(source):
    if digest(source)!=PARENT:raise ValueError('Requires exact protected Dense V4 neutral SHA')
    f=FormativeModel(source)
    data=json.loads(ANCHORS.read_text())
    corners=np.array([data['xy_m'][str(i)] for i in (61,291)])
    # Anchor geometry was measured from an image-free neutral mannequin; use
    # that intrinsic mouth seam, not the fitted V7 profile's mouth height.
    f.mouth=(float(corners[:,1].mean()),float(np.ptp(corners[:,0])/2))
    return f

def body_contour(v):
    # Orthographic head envelope from actual body vertices only. Bin width
    # 3mm, protect outer 1mm of either side and all shoulder/back topology.
    x,y,z=v.T;head=(y>=1.447)&(y<=1.68)
    ids=np.floor((y-1.447)/.003).astype(int)
    protected=~head
    for b in np.unique(ids[head]):
        ix=np.flatnonzero(head&(ids==b))
        if len(ix)>2:
            protected[ix[(x[ix]<=x[ix].min()+.001)|(x[ix]>=x[ix].max()-.001)]]=True
    return protected

def mask_for(v,k,mouth):
    x,y,z=v.T
    if '.mouth.' in k:
        s=1 if k.startswith('L.') else -1
        return (s*x>0)&(np.abs(x)<mouth[1]*1.40)&(abs(y-mouth[0])<.0111)&(z>.1119)
    if '.eye.' in k or '.tearbag.' in k:
        s=1 if k.startswith('L.') else -1
        return (s*x>0)&(abs(x)<.060)&(y>1.53)&(y<1.59)&(z>.1059)
    if k.startswith('nose.'):
        return (abs(x)<.0151)&(y>1.5249)&(y<1.5791)&(z>.1119)
    return np.zeros(len(v),dtype=bool)

def verify_field(f,key,d):
    if not d:raise ValueError('Empty field')
    out={}
    for n,delta in d.items():
        if not np.max(abs(delta))>1e-10:continue
        r=check(n,f.old[n],f.old[n]+delta,f.m.t[n])
        if n=='ContinuousBody':
            allowed=mask_for(f.old[n],key,f.mouth)
            contour=body_contour(f.old[n])
            outside=float(np.max(abs(delta[~allowed]),initial=0.))
            contour_move=float(np.max(abs(delta[contour]),initial=0.))
            if outside>1e-9 or contour_move>1e-9:
                raise ValueError('Independent mask/contour violation '+str((outside,contour_move)))
            r.update(outside_max_m=outside,contour_max_m=contour_move)
        if key.startswith(('L.','R.')) and n.endswith('_'+('R' if key.startswith('L.') else 'L')):
            raise ValueError('Opposite-side mesh moved')
        out[n]=r
    if not out:raise ValueError('No effect')
    return out

def install(source,output,receipt):
    if Path(output).exists() or Path(receipt).exists():raise ValueError('Fresh destinations required')
    f=anchored_neutral(source);m=f.m;schema=m.d['extras']['v4_numeric_schema']
    old_schema=copy.deepcopy(schema['controls'])
    if len(old_schema)!=336:raise ValueError('Unexpected legacy schema size')
    buf=bytearray(m.b);accepted={};rejected={}
    for key,reg in REGISTRY.items():
        try:
            lo,hi=reg['minimum'],reg['maximum']
            ends=[f.fields({key:lo}),f.fields({key:hi})]
            nodes=sorted(set(ends[0])|set(ends[1]))
            if set(ends[0])!=set(ends[1]):raise ValueError('Endpoint mesh set differs')
            if any(not np.isfinite(z).all() or not np.any(z.astype('<f4')) for fields in ends for z in fields.values()):
                raise ValueError('Empty or nonfinite serialized endpoint mesh')
            checks={}
            for sign,field,phys in ((-1,ends[0],lo),(1,ends[1],hi)):
                for w in (.5,1.):
                    ds={n:field[n]*w for n in nodes}
                    qc=verify_field(f,key,ds)
                    get=lambda n:(f.old[n]+ds.get(n,0.),m.t[n])
                    if '.mouth.' in key:
                        oral=inspect_meshes(get,m.mesh);exact,holes=probe(get,m.mesh)
                        if oral or exact or holes:raise ValueError('Oral contact/exposure '+str((oral,exact,holes)))
                    if '.eye.' in key:
                        s=key[0];b,t=get('ContinuousBody');e,et=get('Eyeball_'+s)
                        x,l,h=aperture(b,t,e,et)
                        qc['eye_aperture']={'width_mm':float(np.ptp(x)*1000),'max_height_mm':float(np.max(h-l)*1000)}
                    exact_field=f.fields({key:phys*w})
                    error=max(float(np.linalg.norm(ds[n]-exact_field.get(n,0.),axis=1).max()*1000) for n in nodes)
                    qc['physical_interpolation_max_error_mm']=error
                    checks[str(sign*w)]=qc
            targets=[PREFIX+key+'__MIN',PREFIX+key+'__MAX']
            for n in nodes:
                for tag,field in zip(targets,ends):
                    append_sparse_delta(m.d,buf,m.mesh[n],tag,field[n])
            # Normalized endpoints are explicitly an editable interpolation route,
            # not a claim of exact nonlinear physical parameters at intermediate values.
            schema['controls'][PREFIX+key]={'type':'morph','min':-1.,'max':1.,'default':0.,
                'nodes':nodes,'targets':targets,'group':group_name(key),
                'binding_method':'v8_neutral_endpoint_interpolation','v8_physical_id':key,
                'physical_minimum':lo,'physical_maximum':hi,'physical_unit':reg['unit'],
                'observation':reg['observation'],'regression':'numeric_dispatch_available_not_calibrated'}
            accepted[key]={'samples':checks,'nodes':nodes,
                'projected_positive_vertex_response_mm':{v:max(projected_response(x)[v] for x in ends[1].values()) for v in ('front','oblique','side','back')}}
        except (ValueError,AssertionError) as ex:rejected[key]=str(ex)
    assert {k:schema['controls'][k] for k in old_schema}==old_schema
    schema['v8_neutral_binding']={'source_sha256':digest(source),'normalized_prefix':PREFIX,
          'accepted':list(accepted),'rejected':rejected,'reference_images_used':False,'approved':False}
    pack(m.d,buf,output)
    a=audit(output)
    if a['errors']:raise ValueError('Structural mismatch '+str(a['errors']))
    new,nb=glb(output);old,ob=glb(source)
    assert bytes(nb[:len(ob)])==bytes(ob)
    assert new['skins']==old['skins'] and new['nodes']==old['nodes']
    for mesh0,mesh1 in zip(old['meshes'],new['meshes']):
        p0,p1=mesh0['primitives'][0],mesh1['primitives'][0]
        assert p0['attributes']==p1['attributes'] and p0['indices']==p1['indices']
        assert p1.get('targets',[])[:len(p0.get('targets',[]))]==p0.get('targets',[])
        assert mesh1.get('weights',[])[:len(mesh0.get('weights',[]))]==mesh0.get('weights',[])
    result={'base_sha256':digest(source),'output_sha256':digest(output),'original_schema_preserved':True,
        'legacy_controls':336,'new_controls':len(accepted),'total_schema_controls':len(schema['controls']),
        'accepted':accepted,'rejected':rejected,'old_binary_prefix_identical':True,'neutral_mouth_anchor_m':list(f.mouth),
        'structural':a,'reference_images_used':False,'new_regression_rounds':0,'approved':False}
    Path(receipt).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','output','receipt'):p.add_argument(k)
    a=p.parse_args();r=install(**vars(a))
    print(json.dumps({k:r[k] for k in ('base_sha256','output_sha256','legacy_controls','new_controls','total_schema_controls','rejected','structural')},ensure_ascii=False,indent=2))
