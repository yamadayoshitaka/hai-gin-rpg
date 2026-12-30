"""Generic local PBR material controls for an existing mannequin, no portrait pixels.
Zero is exact identity. Existing texture UVs, geometry, legacy buffers and material IDs
stay intact; affected images are append-only candidate texture views. An iris is the
actual embedded atlas island, resolved by each eye mesh's front UV.
"""
import argparse, io, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from local_mannequin_v5 import Model,effective
from face_material_v6 import raster,weight
from face_material_v7 import lip_weight
from anatomical_precision_v4 import aperture
from material_depth_v10 import iris_geometry,read_texture,write_texture,smooth
from appearance_materials import srgb_to_linear,linear_to_srgb
from audit_anatomy_glb_v4 import read,glb
from numeric_core import pack
from audit_glb import audit
from complete_face_controls import digest
REGISTRY={}
def reg(k,lo,hi,group,description):
    REGISTRY[k]={'minimum':lo,'maximum':hi,'default':0.,'unit':'signed ratio','group':group,'description':description,'observation':'requires_actual_RGB_render'}
for s in ('L','R'):
    reg('mat12.'+s+'.iris.lightness',-.55,.30,'iris_'+s,'existing iris reflectance gain')
    reg('mat12.'+s+'.iris.contrast',-.40,.55,'iris_'+s,'iris luminance microcontrast')
    reg('mat12.'+s+'.iris.warmth',-.35,.35,'iris_'+s,'red/blue balance')
    reg('mat12.'+s+'.sclera.lightness',-.28,.20,'eye_'+s,'existing sclera reflectance')
    reg('mat12.'+s+'.upper_rim.darkness',-.10,.65,'lid_'+s,'upper eyelid pigmentation')
    reg('mat12.'+s+'.lower_rim.darkness',-.10,.40,'lid_'+s,'lower eyelid pigmentation')
    reg('mat12.'+s+'.brow.darkness',-.25,.65,'brow_'+s,'strand reflectance')
for k,lo,hi,description in [('lightness',-.38,.25,'lip color lightness'),('saturation',-.45,.40,'vermilion saturation'),('redness',-.24,.24,'vermilion warm/cool balance')]:
    reg('mat12.lip.'+k,lo,hi,'lip',description)
reg('mat12.hair.lightness',-.35,.35,'hair','strand base reflectance')
reg('mat12.hair.warmth',-.20,.20,'hair','strand warmth')
def validate(profile):
    for k,v in profile.items():
        r=REGISTRY.get(k)
        if r is None or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r['minimum']<=v<=r['maximum']:raise ValueError('Invalid V12 material value '+str(k))
    return {k:float(v) for k,v in profile.items() if v}
def _texture(m,name):
    mat=next(x for x in m.d['materials'] if x['name']==name)
    idx=mat['pbrMetallicRoughness']['baseColorTexture']['index']
    return idx,read_texture(m,idx)[1]
def _linear(im):return srgb_to_linear(im.astype(np.float32)/255)
def _srgb(a):return np.uint8(np.rint(np.clip(linear_to_srgb(np.clip(a,0,1)),0,1)*255))
def _eye(m,p):
    idx,im=_texture(m,'Eye_PhotoTexture');rgb=_linear(im);out=rgb.copy();H,W=im.shape[:2]
    yy,xx=np.mgrid[0:H,0:W];geom=iris_geometry(im);islands=list(geom.values());used=set();stats={}
    for s in ('L','R'):
        n='Eyeball_'+s;v=effective(m,n);pr=m.mesh[n]['primitives'][0];uv=read(m.d,m.b,pr['attributes']['TEXCOORD_0'])
        q=uv[np.argmax(v[:,2])]*[W-1,H-1]
        j=int(np.argmin([np.linalg.norm(q-[cx,cy]) for cx,cy,rx,ry in islands]))
        if j in used:raise ValueError('Iris UV islands not independent')
        used.add(j);cx,cy,rx,ry=islands[j]
        r=np.hypot((xx-cx)/rx,(yy-cy)/ry)
        # pixels outside the actual iris region / its sclera stay identical.
        other=islands[1-j];o=np.hypot((xx-other[0])/other[2],(yy-other[1])/other[3]);own=r<o
        iris=smooth((1.02-r)/.07)*own
        sclera=smooth((r-1.00)/.10)*smooth((1.86-r)/.20)*own
        k='mat12.'+s+'.';dark=p.get(k+'iris.lightness',0.);contrast=p.get(k+'iris.contrast',0.);warm=p.get(k+'iris.warmth',0.);ss=p.get(k+'sclera.lightness',0.)
        local=rgb*(1+dark);low=gaussian_filter(local.mean(2),1.4)
        local=local+(local.mean(2)-low)[...,None]*contrast
        local*=np.array([1+.27*warm,1.,1-.27*warm],np.float32)
        # Preserve the black pupil and actual limbal texture; no photo or painted geometry.
        out+=iris[...,None]*(local-rgb)+sclera[...,None]*(rgb*ss)
        stats[s]={'island':j,'iris_texels':int((iris>.05).sum()),'sclera_texels':int((sclera>.05).sum())}
    return idx,_srgb(out),stats
def _skin(m,p):
    idx,im=_texture(m,'Skin_Atlas');rgb=_linear(im);n='ContinuousBody';v=effective(m,n);t=m.t[n];pr=m.mesh[n]['primitives'][0];uv=read(m.d,m.b,pr['attributes']['TEXCOORD_0'])
    out=rgb.copy();stats={}
    for s in ('L','R'):
        k='mat12.'+s+'.'
        if not any(p.get(k+q,0.) for q in ('upper_rim.darkness','lower_rim.darkness')):continue
        x,lo,hi=aperture(v,t,effective(m,'Eyeball_'+s),m.t['Eyeball_'+s])
        # Compact rim band, no broad painted eyelid geometry.
        up=raster(uv,t,weight(v,x,hi+.0004,.0013),im.shape[:2][::-1])
        down=raster(uv,t,weight(v,x,lo-.0003,.0009),im.shape[:2][::-1])
        d=p.get(k+'upper_rim.darkness',0.)*up+p.get(k+'lower_rim.darkness',0.)*down
        out*=1-d[:,:,None]*np.array([.88,.98,1.],np.float32)
        stats[s]={'upper_mask':int((up>.05).sum()),'lower_mask':int((down>.05).sum())}
    q={k:p.get('mat12.lip.'+k,0.) for k in ('lightness','redness','saturation')}
    if any(q.values()):
        # Measure the existing mouth rather than baking any source-reference pixels.
        from portrait_eyes_lips_v11 import _mouth_geometry
        xs,ys,_=_mouth_geometry(v,t);center=float(np.median(ys));hw=float(np.ptp(xs)/2)
        cfg={'lip_center_y_m':center,'lip_half_width_m':min(.029,max(.014,hw+.0015)),'lip_upper_height_m':.0058,'lip_lower_height_m':.0075,'lip_cupid_m':.0012}
        w=raster(uv,t,lip_weight(v,cfg),im.shape[:2][::-1]);gray=rgb.mean(2)[...,None]
        adjusted=(gray+(rgb-gray)*(1+q['saturation']))*(1+q['lightness'])
        adjusted*=np.array([1+.35*q['redness'],1,1-.35*q['redness']])
        out+=w[...,None]*(adjusted-rgb)
        stats['lip']={'texels':int((w>.05).sum()),'mouth_center_m':center,'halfwidth_m':hw}
    return idx,_srgb(out),stats
def apply(source,profile,destination,receipt):
    p=validate(profile);source=Path(source);dst=Path(destination);rep=Path(receipt)
    if dst.exists() or rep.exists() or source.resolve()==dst.resolve():raise ValueError('Fresh candidate paths only')
    before=digest(source);m=Model(source);buf=bytearray(m.b);stats={};images={}
    if any('iris.' in k or 'sclera.' in k for k in p):
        idx,im,s=_eye(m,p);imold=read_texture(m,idx)[1];images['eye']={'texels_changed':int(np.count_nonzero(np.any(im!=imold,axis=2))),**s};source_index=m.d['textures'][idx]['source'];write_texture(m,buf,source_index,im)
    if any('rim.darkness' in k or 'mat12.lip.' in k for k in p):
        idx,im,s=_skin(m,p);imold=read_texture(m,idx)[1];images['skin']={'texels_changed':int(np.count_nonzero(np.any(im!=imold,axis=2))),**s};source_index=m.d['textures'][idx]['source'];write_texture(m,buf,source_index,im)
    for side in ('L','R'):
        k='mat12.'+side+'.brow.darkness'
        if k not in p:continue
        n='Eyebrow_'+side;mid=m.mesh[n]['primitives'][0]['material'];mat=m.d['materials'][mid];factor=mat['pbrMetallicRoughness'].get('baseColorFactor',[1.,1.,1.,1.])
        mat['pbrMetallicRoughness']['baseColorFactor']=[float(np.clip(x*(1-p[k]),0,1)) for x in factor[:3]]+[factor[3]]
        stats[n]=mat['pbrMetallicRoughness']['baseColorFactor']
    if any(k.startswith('mat12.hair.') for k in p):
        mids={m.mesh[n]['primitives'][0]['material'] for n in m.mesh if n.startswith('Hair_')}
        for i in mids:
            mat=m.d['materials'][i]['pbrMetallicRoughness'];f=mat.get('baseColorFactor',[1.,1.,1.,1.]);gain=1+p.get('mat12.hair.lightness',0.);w=p.get('mat12.hair.warmth',0.)
            mat['baseColorFactor']=[float(np.clip(x*gain*y,0,1)) for x,y in zip(f[:3],[1+.3*w,1,1-.3*w])]+[f[3]]
            stats['hair_material_'+str(i)]=mat['baseColorFactor']
    m.d.setdefault('extras',{})['v12_local_material_profile']={'values':p,'reference_pixels_used':False,'approved':False}
    pack(m.d,buf,dst);a=audit(dst);d,b=glb(dst);old,ob=glb(source)
    if a['errors'] or digest(source)!=before or b[:len(ob)]!=ob:raise ValueError('Material export failed')
    for k in ('nodes','meshes','skins','accessors'):assert d[k]==old[k]
    r={'source_sha256':before,'output_sha256':digest(dst),'profile':p,'images':images,'materials':stats,'geometry_unchanged':True,'original_binary_prefix_unchanged':True,'approved':False}
    rep.write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('profile');a.add_argument('output');a.add_argument('receipt');q=a.parse_args();p=json.loads(Path(q.profile).read_text());print(json.dumps(apply(q.source,p.get('values',p),q.output,q.receipt),ensure_ascii=False))
