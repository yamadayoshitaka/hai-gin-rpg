"""P535: surgical glTF vertex-color correction; no geometry/rig edits."""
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
def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args()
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
                lum=rgb@np.array([.2126,.7152,.0722])
                tint=np.array([.97,1.,1.045]);tint/=tint@np.array([.2126,.7152,.0722])
                out=np.clip(lum[:,None]*tint,0,1)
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
    dest=a.out/'lucia_P535_silver_hair.glb';write_glb(dest,j,bytes(data))
    jr,br=read_glb(dest);assert jr==j and br[:len(b)]==b
    report={'character':'lucia','source_sha256':digest(a.source.read_bytes()),'output_sha256':digest(dest.read_bytes()),'hair_color':'cool silver gray','changes':changes,'unchanged_original_binary':True,'non_color_scene_data_unchanged':True,'untouched_materials':sorted(untouched),'ambiguous_detail_material_preserved':True,'releaseApproved':False,'visual_review_required':True}
    (a.out/'audit.json').write_text(json.dumps(report,indent=2))
    print('P535_SILVER_HAIR_PATCH_VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':main()
