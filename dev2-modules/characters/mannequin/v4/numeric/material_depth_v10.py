"""Reference-independent iris/eye optics and measured facial UV microstructure.

Use only the mannequin's embedded atlas, actual mesh UV and procedural noise.
No photo registration or copied portrait pixels. Preserve every geometry stream,
old material IDs (existing textures are updated by appending a new image view).
Independent controls may be tested on a fresh upstream GLB; not cumulative.
"""
import argparse,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,label,find_objects,map_coordinates
from local_mannequin_v5 import Model,effective
from face_material_v6 import raster
from audit_anatomy_glb_v4 import read,glb
from numeric_core import pack
from audit_glb import audit
from complete_face_controls import digest

REGISTRY={
    'skin.pore_strength':(0.,1.), 'skin.roughness_variation':(0.,1.),
    'skin.tzone_smoothness':(0.,1.), 'eye.roughness_factor':(.25,1.),
    'eye.clearcoat':(0.,.40),'eye.specular':(.1,.55)}
for s in ('L','R'):
    REGISTRY.update({s+'.iris.pupil_ratio':(.22,.48),s+'.iris.contrast':(0.,1.),
        s+'.iris.limbus':(0.,1.),s+'.iris.tint':(-1.,1.),s+'.sclera.redness':(0.,1.)})
DEFAULTS={'skin.pore_strength':.48,'skin.roughness_variation':.45,'skin.tzone_smoothness':.34,
          'eye.roughness_factor':.76,'eye.clearcoat':.18,'eye.specular':.24}
for s in ('L','R'):
    DEFAULTS.update({s+'.iris.pupil_ratio':.32,s+'.iris.contrast':.68,s+'.iris.limbus':.55,
                     s+'.iris.tint':.15,s+'.sclera.redness':.12})
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def read_texture(m,tex_id):
    i=m.d['textures'][tex_id]['source'];v=m.d['bufferViews'][m.d['images'][i]['bufferView']]
    o=v.get('byteOffset',0);image=Image.open(io.BytesIO(m.b[o:o+v['byteLength']])).convert('RGB')
    return i,np.array(image)
def write_texture(m,b,i,a):
    data=io.BytesIO();Image.fromarray(a.astype(np.uint8)).save(data,format='PNG',compress_level=6)
    b.extend(b'\0'*(-len(b)%4));o=len(b);q=data.getvalue();b.extend(q)
    m.d['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(q)})
    m.d['images'][i]['bufferView']=len(m.d['bufferViews'])-1;m.d['images'][i]['mimeType']='image/png'
def iris_geometry(rgb):
    # connected dark iris islands, not image-dependent facial feature fitting.
    gray=rgb.astype(float).mean(2);lab,n=label(gray<100)
    counts=np.bincount(lab.ravel());good=np.argsort(counts[1:])[-2:]+1
    if min(counts[good])<gray.size*.008:raise ValueError('Cannot identify embedded iris UV islands')
    boxes=find_objects(lab);centres=[]
    for i in good:
        ay,ax=boxes[i-1];cy=(ay.start+ay.stop-1)*.5;cx=(ax.start+ax.stop-1)*.5
        radius_x=(ax.stop-ax.start)/2.;radius_y=(ay.stop-ay.start)/2.
        centres.append((cx,cy,radius_x,radius_y))
    centres.sort(key=lambda z:z[0]);return dict(zip(('L','R'),centres))
def iris_edit(src,profile):
    H,W=src.shape[:2];out=src.copy(); yy,xx=np.mgrid[0:H,0:W]
    geom=iris_geometry(src);stats={}
    for s,(cx,cy,rx,ry) in geom.items():
        dx=(xx-cx)/rx;dy=(yy-cy)/ry;r=np.hypot(dx,dy);ang=np.arctan2(dy,dx)
        pupil=profile[s+'.iris.pupil_ratio'];contrast=profile[s+'.iris.contrast'];limbus=profile[s+'.iris.limbus'];tint=profile[s+'.iris.tint']
        # Remap the existing iris fibers around a new pupil (radial resampling).
        # The original pupil radius is measured from its dark central component.
        disc=(r<.55)&(src.astype(float).mean(2)<19)
        orig=float(np.sqrt(disc.sum()/np.pi/(rx*ry)))
        orig=float(np.clip(orig,.25,.45))
        rr=np.where(r<pupil,r/pupil*orig,orig+np.clip((r-pupil)/(1-pupil),0,1)*(1-orig))
        track=(r<1.02);cyi=cy+ry*rr*np.sin(ang);cxi=cx+rx*rr*np.cos(ang)
        remap=np.stack([map_coordinates(src[...,i].astype(np.float32),[cyi,cxi],order=1,mode='nearest') for i in range(3)],axis=2)
        gray=remap.mean(2);fib=(gray-gaussian_filter(gray,1.4))
        # fine angular fibers continue to follow the photographed anatomical texture;
        # the achromatic microfield is procedural and contains no simulated highlights.
        radial=.55*np.sin(97*ang+5.6*r)+.28*np.sin(163*ang-9*r)+.17*np.sin(233*ang+1.5*np.cos(7*ang))
        col=gray*(1+.18*contrast)+fib*contrast*.85+radial*(1.8+7.0*contrast)*smooth((r-pupil)/.06)*smooth((1-r)/.08)
        # A darker limbal ring fades continuously rather than painting a hard black border.
        col*=1-.47*limbus*np.exp(-((r-.94)/.055)**2)
        # Achromatic neutral iris; tint is an independent warm/cool attenuation.
        chroma=np.array([1-.045*tint,1+.015*tint,1+.11*tint])
        rgb=col[:,:,None]*chroma
        pupil_mask=smooth((r-pupil+.009)/.020)
        rgb=rgb*pupil_mask[:,:,None]+np.array([4.,4.,5.])*(1-pupil_mask[:,:,None])
        irisblend=smooth((1.012-r)/.025)
        # Keep sclera and UV island boundary; increase lacrimal-side tint only in
        # existing scleral perimeter, from a compact anatomical mask.
        red=smooth((r-1.055)/.20)*smooth((1.92-r)/.55)*(.3+.7*abs(np.cos(ang))**4)
        t=out.astype(float)
        t+=red[:,:,None]*profile[s+'.sclera.redness']*np.array([6.,-12.,-12.])
        t=t*(1-irisblend[:,:,None])+np.clip(rgb,0,255)*irisblend[:,:,None]
        new=np.rint(np.clip(t,0,255)).astype(np.uint8);changed=np.any(new!=out,axis=2)
        stats[s]={'centre_px':[cx,cy],'radii_px':[rx,ry],'old_pupil_radius_ratio':orig,
                  'new_pupil_radius_ratio':pupil,'changed_texels':int(changed.sum()),
                  'outside_support_changed':int(np.count_nonzero(changed&(r>=1.92)))}
        if stats[s]['outside_support_changed']:raise ValueError('Iris isolation violation')
        out=new
    return out,stats
def skin_fields(m,normal,rough,profile):
    n='ContinuousBody';v=effective(m,n);t=m.t[n];p=m.mesh[n]['primitives'][0]
    uv=read(m.d,m.b,p['attributes']['TEXCOORD_0']);x,y,z=v.T
    # broad forehead/cheeks/nose support excluding neck, rear and mouth.
    w=smooth((y-1.445)/.035)*smooth((z-.080)/.026)*smooth((1.68-y)/.025)
    lip=np.exp(-((x/.024)**4+((y-1.497)/.012)**4))
    w*=1-lip
    H,W=normal.shape[:2]
    mask=raster(uv,t,w,(W,H))
    if rough.shape[:2]!=(H,W):raise ValueError('Expected common skin atlas dimensions')
    zone=raster(uv,t,w*np.exp(-(x/.019)**2)*np.exp(-((y-1.565)/.055)**2),(W,H))
    gen=np.random.default_rng(35942);noise=gen.normal(size=(H,W)).astype(np.float32)
    g1=gaussian_filter(noise,.85);g2=gaussian_filter(noise,2.8)
    height=(g1-g2)*.85+gaussian_filter(noise,6)*.6
    gy,gx=np.gradient(height)
    # tangent-space slopes: low relief pores, not sculptural wrinkles. No
    # high-frequency colour noise or photographic baked highlights.
    amp=profile['skin.pore_strength']*mask;strength=22.
    norm=normal.astype(np.float32);norm[:,:,0]+=strength*amp*gx;norm[:,:,1]-=strength*amp*gy
    vec=(norm/127.5-1);vec/=np.maximum(np.linalg.norm(vec,axis=2,keepdims=True),1e-8)
    norm=np.clip(np.rint((vec+1)*127.5),0,255).astype(np.uint8)
    norm=np.where((amp>.001)[:,:,None],norm,normal)
    r=rough.astype(np.float32);field=(gaussian_filter(noise,2)-gaussian_filter(noise,15))*25
    r[:,:,1]+=profile['skin.roughness_variation']*mask*field-18*profile['skin.tzone_smoothness']*zone
    r=np.rint(np.clip(r,0,255)).astype(np.uint8)
    stats={'face_mask_texels':int((mask>.05).sum()),'normal_changed_texels':int(np.any(norm!=normal,axis=2).sum()),
           'roughness_changed_texels':int(np.any(r!=rough,axis=2).sum()),'normal_outside_mask_delta':int(np.any(norm!=normal,axis=2)[mask<=.001].sum()),
           'normal_max_channel_delta':int(np.max(np.abs(norm.astype(int)-normal.astype(int)))),
           'roughness_max_channel_delta':int(np.max(np.abs(r.astype(int)-rough.astype(int))))}
    return norm,r,stats
def run(source,output,report,profile=None):
    profile={**DEFAULTS,**(profile or {})}
    if set(profile)!=set(REGISTRY):raise ValueError('Unknown material control')
    for k,v in profile.items():
        lo,hi=REGISTRY[k]
        if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(k)
    if Path(output).exists() or Path(report).exists():raise ValueError('Fresh output required')
    m=Model(source)
    if 'v10_material_depth' in m.d.get('extras',{}):raise ValueError('Use upstream input, not already edited material')
    skin=next(x for x in m.d['materials'] if x['name']=='Skin_Atlas')
    eye=next(x for x in m.d['materials'] if x['name']=='Eye_PhotoTexture')
    n,normal=read_texture(m,skin['normalTexture']['index'])
    r,rough=read_texture(m,skin['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
    i,base=read_texture(m,eye['pbrMetallicRoughness']['baseColorTexture']['index'])
    norm,rough,skin_stats=skin_fields(m,normal,rough,profile)
    iris,eye_stats=iris_edit(base,profile)
    buf=bytearray(m.b)
    write_texture(m,buf,n,norm);write_texture(m,buf,r,rough);write_texture(m,buf,i,iris)
    eye_ids={pr['material'] for n in ('Eyeball_L','Eyeball_R') for pr in m.mesh[n]['primitives']}
    for mid in eye_ids:
        actual=m.d['materials'][mid];actual['pbrMetallicRoughness']['roughnessFactor']=profile['eye.roughness_factor']
        actual['extensions']['KHR_materials_clearcoat']['clearcoatFactor']=profile['eye.clearcoat']
        actual['extensions']['KHR_materials_specular']['specularFactor']=profile['eye.specular']
    m.d['extras']['v10_material_depth']={'profile':profile,'registry':REGISTRY,'reference_images_used':False,'approved':False}
    pack(m.d,buf,output)
    d,b=glb(output);old,_=glb(source)
    assert bytes(b[:len(m.b)])==bytes(m.b)
    for k in ('meshes','nodes','skins','accessors'):
        assert d[k]==old[k],k
    a=audit(output)
    if a['errors']:raise ValueError(a['errors'])
    result={'source_sha256':digest(source),'output_sha256':digest(output),'profile':profile,'skin':skin_stats,
            'eye':eye_stats,'structure':a,'geometry_changed':False,'old_binary_prefix_identical':True,
            'scope':'UV texture and optical material only; no shape or original portrait fitting','reference_images_used':False,'approved':False}
    Path(report).write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','output','report'):p.add_argument(k)
    p.add_argument('--profile')
    a=p.parse_args();profile=json.loads(Path(a.profile).read_text()) if a.profile else None
    print(json.dumps(run(a.source,a.output,a.report,profile),indent=2))
