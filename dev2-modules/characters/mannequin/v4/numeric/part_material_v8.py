"""Independent skin UV and part material control for an existing mannequin GLB.
No portrait transfer. Geometry stays byte-for-byte unchanged. Test values do not
constitute original-image fitting or formally approved appearance.
"""
import argparse, copy, io, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from local_mannequin_v5 import Model,effective
from anatomical_precision_v4 import aperture
from face_material_v6 import raster,weight
from face_material_v7 import lip_weight
from appearance_materials import srgb_to_linear,linear_to_srgb
from audit_anatomy_glb_v4 import read
from audit_glb import audit
from numeric_core import pack
from complete_face_controls import digest
from local_precision_v8 import compact

REGISTRY={}
for side in ('L','R'):
    for part in ('upper_lid','lower_lid','tearbag','brow_skin','iris','brow_hair','lash'):
        REGISTRY[f'{side}.{part}.gain']=(-.18,.18)
for part in ('lip','nose_ridge','hair','hairline'):
    REGISTRY[f'{part}.gain']=(-.18,.18)

def build_masks(m):
    n='ContinuousBody';v=effective(m,n);t=m.t[n]
    x,y,z=v.T; masks={}
    for s in ('L','R'):
        xs,lo,hi=aperture(v,t,effective(m,'Eyeball_'+s),m.t['Eyeball_'+s])
        masks[s+'.upper_lid.gain']=weight(v,xs,hi+.0007,.0012)
        masks[s+'.lower_lid.gain']=weight(v,xs,lo-.00055,.0010)
        masks[s+'.tearbag.gain']=weight(v,xs,lo-.0048,.0018)
        roots=effective(m,'Eyebrow_'+s).reshape(-1,5,4,3)[:,0].mean(1)
        dist=cKDTree(roots[:,:2]).query(v[:,:2])[0]
        masks[s+'.brow_skin.gain']=np.exp(-.5*(dist/.0012)**2)*(z>.105)
    masks['lip.gain']=lip_weight(v,dict(lip_half_width_m=.022,lip_center_y_m=1.502,
        lip_upper_height_m=.0048,lip_lower_height_m=.007,lip_cupid_m=.0008))
    masks['nose_ridge.gain']=compact(x/.014)*compact((y-1.555)/.024)*(z>.112)
    roots=np.concatenate([effective(m,n).reshape(-1,27,7,3)[:,0].mean(1)
                          for n in m.mesh if n.startswith(('Hair_R9_fringe_','Hair_R9_temple_'))])
    dist=cKDTree(roots).query(v)[0]
    masks['hairline.gain']=compact(dist/.008)*(y>1.59)
    return masks

def run(source,profile,output,report):
    if Path(output).exists() or Path(report).exists():raise ValueError('Fresh paths required')
    for k,a in profile.items():
        lo,hi=REGISTRY[k]
        if isinstance(a,bool) or not isinstance(a,(float,int)) or not math.isfinite(a) or not lo<=a<=hi:raise ValueError(k)
    m=Model(source); original_length=len(m.b)
    n='ContinuousBody';p=m.mesh[n]['primitives'][0];uv=read(m.d,m.b,p['attributes']['TEXCOORD_0'])
    mat=next(a for a in m.d['materials'] if a['name']=='Skin_Atlas')['pbrMetallicRoughness']
    i=m.d['textures'][mat['baseColorTexture']['index']]['source']
    view=m.d['bufferViews'][m.d['images'][i]['bufferView']];off=view.get('byteOffset',0)
    im=Image.open(io.BytesIO(m.b[off:off+view['byteLength']])).convert('RGB')
    rgb=srgb_to_linear(np.asarray(im,np.float32)/255.)
    gain=np.ones(rgb.shape[:2],np.float32);mask_counts={}
    masks=build_masks(m)
    for k,w in masks.items():
        mask=raster(uv,m.t[n],w,im.size)
        mask_counts[k]=int((mask>.05).sum())
        if not mask_counts[k]:raise ValueError('Empty UV region '+k)
        gain*=1+profile.get(k,0.)*mask
    changed=np.clip(rgb*gain[:,:,None],0,1)
    img=Image.fromarray(np.uint8(np.rint(np.clip(linear_to_srgb(changed),0,1)*255)))
    data=io.BytesIO();img.save(data,format='PNG');bb=data.getvalue()
    buf=bytearray(m.b);buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(bb)
    m.d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(bb)})
    m.d['images'][i]['bufferView']=len(m.d['bufferViews'])-1;m.d['images'][i]['mimeType']='image/png'
    material_clones={}
    for name,mesh in m.mesh.items():
        s=name[-1];k=None
        if name.startswith('Eyeball_'):k=s+'.iris.gain'
        elif name.startswith('Eyebrow_'):k=s+'.brow_hair.gain'
        elif name.startswith('Lashes_'):k=s+'.lash.gain'
        elif name.startswith('Hair_'):k='hair.gain'
        if k is None:continue
        value=profile.get(k,0)
        if not value:continue
        for pr in mesh['primitives']:
            mid=pr['material'];key=(mid,k)
            if key not in material_clones:
                new=copy.deepcopy(m.d['materials'][mid])
                new['name']+='__V8_'+k
                pbr=new.setdefault('pbrMetallicRoughness',{})
                v=pbr.get('baseColorFactor',[1.,1.,1.,1.])
                pbr['baseColorFactor']=[float(np.clip(c*(1+value),0,1)) for c in v[:3]]+[v[3]]
                material_clones[key]=len(m.d['materials']);m.d['materials'].append(new)
            pr['material']=material_clones[key]
    m.d['extras']['v8_part_material']={'registry':REGISTRY,'profile':profile,
        'source':'anatomical UV mask or independent mesh material, no portrait pixels','approved':False}
    pack(m.d,buf,output);structure=audit(output)
    if structure['errors']:raise ValueError(str(structure['errors']))
    new,nb=__import__('audit_anatomy_glb_v4').glb(output)
    assert bytes(nb[:original_length])==bytes(m.b)
    result={'source_sha256':digest(source),'output_sha256':digest(output),'profile':profile,
        'parameters':len(REGISTRY),'uv_mask_pixels':mask_counts,'original_binary_prefix_identical':True,
        'new_materials':len(material_clones),'changed_texture_pixels':int(np.any(np.asarray(img)!=np.asarray(im),axis=2).sum()),
        'structure':structure,'approved':False,'reference_images_used':False}
    Path(report).write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('source','profile','output','report'):a.add_argument(k)
    args=a.parse_args();print(json.dumps(run(args.source,json.loads(Path(args.profile).read_text()),args.output,args.report),indent=2))
