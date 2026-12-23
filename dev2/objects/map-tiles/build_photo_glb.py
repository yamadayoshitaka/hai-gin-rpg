"""Build standalone candidate GLBs from imported photographic PBR maps."""
import json,struct,hashlib
from pathlib import Path
from PIL import Image
import io
ROOT=Path('/tmp/dev2-photo-pbr')
def build(entry):
    tile=entry['tileId']; blob=bytearray(); views=[]; access=[]; images=[]
    def view(data,target=None):
        blob.extend(b'\0'*((-len(blob))%4)); offset=len(blob);blob.extend(data)
        v={'buffer':0,'byteOffset':offset,'byteLength':len(data)}
        if target:v['target']=target
        views.append(v);return len(views)-1
    def attr(values,kind,count,mins=None,maxs=None):
        v=view(struct.pack('<'+'f'*len(values),*values),34962)
        a={'bufferView':v,'componentType':5126,'count':count,'type':kind}
        if mins is not None:a.update(min=mins,max=maxs)
        access.append(a);return len(access)-1
    pos=attr([-2,0,-2,-2,0,2,2,0,2,2,0,-2],'VEC3',4,[-2,0,-2],[2,0,2])
    norm=attr([0,1,0]*4,'VEC3',4)
    uv=attr([0,0,0,1,1,1,1,0],'VEC2',4)
    idx=len(access);access.append({'bufferView':view(struct.pack('<6H',0,1,2,0,2,3),34963),'componentType':5123,'count':6,'type':'SCALAR'})
    for kind in ('basecolor','normal','roughness'):
        data=(ROOT/entry['maps'][kind]['path']).read_bytes()
        if kind=='roughness':
            with Image.open(io.BytesIO(data)) as im:
                g=im.convert('L'); packed=Image.merge('RGB',(Image.new('L',g.size,255),g,Image.new('L',g.size,0))); out=io.BytesIO();packed.save(out,format='JPEG',quality=92,subsampling=0);data=out.getvalue()
        images.append({'bufferView':view(data),'mimeType':'image/jpeg'})
    blob.extend(b'\0'*((-len(blob))%4))
    doc={'asset':{'version':'2.0','generator':'DEV2 photo PBR candidate'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':pos,'NORMAL':norm,'TEXCOORD_0':uv},'indices':idx,'material':0}]}],'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2},'metallicFactor':0,'roughnessFactor':1},'normalTexture':{'index':1,'scale':1}}],'textures':[{'source':i,'sampler':0} for i in range(3)],'samplers':[{'wrapS':10497,'wrapT':10497,'magFilter':9729,'minFilter':9987}],'images':images,'buffers':[{'byteLength':len(blob)}],'bufferViews':views,'accessors':access}
    raw=json.dumps(doc,separators=(',',':')).encode();raw+=b' '*((-len(raw))%4)
    out=b'glTF'+struct.pack('<II',2,28+len(raw)+len(blob))+struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(blob),b'BIN\0')+blob
    dest=ROOT/tile/'candidate.glb';dest.write_bytes(out)
    return {'tileId':tile,'path':str(dest.relative_to(ROOT)),'bytes':len(out),'sha256':hashlib.sha256(out).hexdigest(),'approved':False,'geometry':'flat surface candidate'}
def main():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    results=[build(e) for e in manifest['entries']]
    (ROOT/'glb-manifest.json').write_text(json.dumps(results,indent=2))
    print('GLB candidates:',len(results))
if __name__=='__main__':main()
