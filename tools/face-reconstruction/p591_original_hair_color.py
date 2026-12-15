"""P591: match verified original hair color; preserve geometry, rig and non-hair materials."""
import argparse, copy, hashlib, json, struct
from pathlib import Path
import numpy as np
def digest(b): return hashlib.sha256(b).hexdigest()
def read_glb(p):
    raw=p.read_bytes()
    magic,version,size=struct.unpack_from('<4sII',raw)
    assert magic==b'glTF' and version==2 and size==len(raw)
    n,t=struct.unpack_from('<I4s',raw,12); assert t==b'JSON'
    j=json.loads(raw[20:20+n])
    m,t=struct.unpack_from('<I4s',raw,20+n);assert t==b'BIN\x00' and 28+n+m==len(raw)
    return j,raw[28+n:]
def write_glb(p,j,b):
    a=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
    a+=b' '*((-len(a))%4);b+=b'\0'*((-len(b))%4)
    p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(a)+len(b))+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(b),b'BIN\x00')+b)
# The immutable P503 originals determine color; no character-specific tint.
from PIL import Image
from scipy import ndimage as ndi
from p527_source_recognition import hair_regions
LUMA=np.array([.2126,.7152,.0722])
def linear(s):
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
def srgb(s):
    s=np.clip(s,0,1)
    return np.where(s<=.0031308,12.92*s,1.055*s**(1/2.4)-.055)
def reference_palette(root,character):
    manifest=json.loads((root/'candidate_manifest.json').read_text())
    assert manifest['character']==character,'reference identity mismatch'
    bins=np.linspace(0,1,21); per_view=[]; audit=[]
    for key,rec in sorted(manifest['slots'].items()):
        # Use only directional hair photographs, never isolated jewelry/ribbon slots.
        if key not in {'hair/'+v for v in ('front','back','left','right','left_profile','right_profile','left_45','right_45','left_rear_45','right_rear_45','top','bottom')}:continue
        path=root/rec['path']
        assert path.resolve().is_relative_to(root.resolve())
        raw=path.read_bytes()
        assert digest(raw)==rec['sha256'],key
        a=np.array(Image.open(path).convert('RGBA'))
        valid=a[:,:,3]>=220
        if valid.sum()<100 or valid.mean()>.96:continue
        material,_,_=hair_regions(a[:,:,:3].copy(),valid)
        safe=ndi.binary_erosion(valid,iterations=2)&~ndi.binary_dilation(material,iterations=2)
        if safe.sum()<100:continue
        px=a[:,:,:3][safe].astype(float)/255
        rgb=linear(px);lum=rgb@LUMA
        ok=lum>.015
        rgb=rgb[ok];lum=lum[ok]
        if len(lum)<100:continue
        ratios=rgb/lum[:,None]
        med=np.median(ratios,axis=0)
        # Eliminate remaining unusual material pixels, without specifying a hair hue.
        dist=np.linalg.norm(ratios-med,axis=1)
        take=dist<=max(.08,float(np.quantile(dist,.85)))
        rgb=rgb[take];lum=lum[take];ratios=ratios[take]
        if len(lum)<100:continue
        curves=[]
        for center in bins:
            ids=np.abs(lum-center)<=.075
            curves.append(np.median(ratios[ids],axis=0) if ids.sum()>=30 else np.full(3,np.nan))
        curve=np.asarray(curves)
        populated=np.isfinite(curve[:,0])
        if populated.sum()<2:continue
        for c in range(3):curve[:,c]=np.interp(bins,bins[populated],curve[populated,c])
        per_view.append(curve)
        audit.append({'slot':key,'sha256':rec['sha256'],'pixels':len(lum),'median_srgb':(srgb(np.median(rgb,axis=0))*255).tolist()})
    assert len(per_view)>=3 and any(x['slot']=='hair/front' for x in audit),'insufficient verified hair color references'
    curve=np.median(np.stack(per_view),axis=0)
    curve/= (curve@LUMA)[:,None]
    return bins,curve,audit
def source_color(rgb,bins,curve):
    lum=np.clip(rgb@LUMA,0,1)
    ratio=np.column_stack([np.interp(lum,bins,curve[:,i]) for i in range(3)])
    target=lum[:,None]*ratio
    # Gamut-safe blend toward equal-channel luminance, retaining brightness.
    excess=np.maximum(target-lum[:,None],0)
    scale=np.minimum(1,np.min(np.divide(1-lum[:,None],excess,out=np.full_like(excess,np.inf),where=excess>1e-12),axis=1))
    return np.clip(lum[:,None]+scale[:,None]*(target-lum[:,None]),0,1)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--character',required=True);ap.add_argument('--reference',required=True,type=Path);a=ap.parse_args()
    bins,curve,refs=reference_palette(a.reference,a.character)
    a.out.mkdir(parents=True,exist_ok=True)
    j,b=read_glb(a.source);old=copy.deepcopy(j);data=bytearray(b)
    assert len(j['buffers'])==1 and j.get('skins') and j.get('animations')
    assert not j.get('extensionsRequired'), 'inspect extension before patching'
    mapped={};changes=[];untouched=set()
    for mi,mesh in enumerate(j['meshes']):
        for pi,prim in enumerate(mesh['primitives']):
            mat=j['materials'][prim['material']] if 'material' in prim else {}
            name=mat.get('name','')
            # Allow exact Blender numeric suffixes, never use broad hair-name matching.
            stem=name.split('.')[0]
            if stem!='P527_hair_continuous_source_color':
                untouched.add(name);continue
            pbr=mat.get('pbrMetallicRoughness',{})
            assert 'baseColorTexture' not in pbr and np.allclose(pbr.get('baseColorFactor',[1,1,1,1]),[1,1,1,1]),name
            idx=prim['attributes']['COLOR_0']
            if idx not in mapped:
                ac=j['accessors'][idx];bv=j['bufferViews'][ac['bufferView']]
                assert not ac.get('sparse') and bv['buffer']==0 and ac['type'] in ('VEC3','VEC4')
                dtype={5121:np.dtype('u1'),5123:np.dtype('<u2'),5126:np.dtype('<f4')}[ac['componentType']]
                if dtype.kind=='u':assert ac.get('normalized') is True
                cols=int(ac['type'][-1]);stride=bv.get('byteStride',dtype.itemsize*cols)
                offset=bv.get('byteOffset',0)+ac.get('byteOffset',0)
                assert stride>=cols*dtype.itemsize
                arr=np.ndarray((ac['count'],cols),dtype=dtype,buffer=b,offset=offset,strides=(stride,dtype.itemsize)).copy()
                scale=float(np.iinfo(dtype).max) if dtype.kind=='u' else 1.
                rgb=arr[:,:3].astype(np.float64)/scale
                assert np.isfinite(rgb).all() and rgb.min()>=0 and rgb.max()<=1.00001
                # glTF vertex colors are linear. Keep source luminance and strand contrast.
                lum=rgb@LUMA
                out=source_color(rgb,bins,curve)
                arr[:,:3]=np.rint(out*scale).astype(dtype) if dtype.kind=='u' else out.astype(dtype)
                data.extend(bytes((-len(data))%4));off=len(data);payload=arr.tobytes();data.extend(payload)
                vi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(payload),'target':34962})
                new=copy.deepcopy(ac);new['bufferView']=vi;new['byteOffset']=0;new.pop('min',None);new.pop('max',None)
                ni=len(j['accessors']);j['accessors'].append(new);mapped[idx]=ni
                changes.append({'old_accessor':idx,'new_accessor':ni,'vertices':ac['count'],'before_linear_rgb_mean':rgb.mean(0).tolist(),'after_linear_rgb_mean':out.mean(0).tolist(),'mean_luminance_error':float(np.mean(abs(out@np.array([.2126,.7152,.0722])-lum)))})
            prim['attributes']['COLOR_0']=mapped[idx]
    assert changes,'No confirmed hair material was found; do not alter arbitrary meshes'
    j['buffers'][0]['byteLength']=len(data)
    # Compare the old JSON after undoing only the allowed accessor changes.
    reverse={v:k for k,v in mapped.items()};check=copy.deepcopy(j)
    for mesh in check['meshes']:
        for prim in mesh['primitives']:
            at=prim['attributes'];idx=at.get('COLOR_0')
            if idx in reverse:at['COLOR_0']=reverse[idx]
    check['accessors']=check['accessors'][:len(old['accessors'])]
    check['bufferViews']=check['bufferViews'][:len(old['bufferViews'])]
    check['buffers']=old['buffers']
    assert check==old and data[:len(b)]==b
    dest=a.out/(a.character+'_P591.glb');write_glb(dest,j,bytes(data))
    jr,br=read_glb(dest);assert jr==j and br[:len(b)]==b
    report={'character':a.character,'source_sha256':digest(a.source.read_bytes()),'output_sha256':digest(dest.read_bytes()),'hair_color':'measured P503 native hair reference chromaticity by luminance','references':refs,'reference_luminance_bins':bins.tolist(),'reference_linear_ratios':curve.tolist(),'changes':changes,'unchanged_original_binary':True,'non_color_scene_data_unchanged':True,'untouched_materials':sorted(untouched),'ambiguous_detail_material_preserved':True,'releaseApproved':False,'visual_review_required':True}
    (a.out/'audit.json').write_text(json.dumps(report,indent=2))
    print('P591_ORIGINAL_HAIR_COLOR_VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':main()
