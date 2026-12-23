"""Build standalone candidate GLBs from imported photographic PBR maps."""
import json,struct,hashlib,math
from pathlib import Path
from PIL import Image
import io
REGISTRY=Path(__file__).resolve().parents[1]/'registry.json'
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
    # Dimensions and surface class are read from the central object registry.
    rows=json.loads(REGISTRY.read_text())['items']
    registered=[r for r in rows if r.get('tileId')==tile and r.get('active') is True and r.get('approved') is True]
    if len(registered)!=1:raise ValueError(f'{tile}: expected one active registered source')
    row=registered[0];dims=row['dimensions'];w=float(dims['width']);d=float(dims['depth']);h=float(dims['height'])
    water=row.get('materialCandidateRequirements',{}).get('surfaceType')=='water'
    vertical=row.get('materialCandidateRequirements',{}).get('geometry')=='vertical'
    if min(w,d,h)<=0:raise ValueError('invalid dimensions')
    # Actual displacement is optional. Colors stay photographic, never reused as height.
    height_map=entry['maps'].get('height')
    samples=None
    n=32 if not water or vertical else 8
    if height_map:
        with Image.open(ROOT/height_map['path']) as image:
            samples=list(image.convert('L').resize((n+1,n+1),Image.Resampling.LANCZOS).getdata())
    positions=[];normals=[];uvs=[];indices=[];tangents=[]
    def normalize(v):
        length=math.sqrt(sum(x*x for x in v))
        return [x/length for x in v]
    def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    def height_at(i,j):
        u=i/n;v=j/n
        edge=math.sin(math.pi*u)*math.sin(math.pi*v)
        # Explicit slope profile is part of geometry, not a synthesized albedo.
        if vertical:
            return h*(1-v)
        if not water and h>1:
            # A steep irregular ridge rather than a flat-topped rectangular block.
            transition=max(0,min(1,(v-.22)/.56))
            ridge=transition*transition*(3-2*transition)*(0.88+0.12*math.sin(math.pi*u))
            relief=(samples[j*(n+1)+i]/255-.5)*min(.22,h*.1)*edge if samples else 0
            return max(0,min(h,h*ridge+relief))
        if water:return 0
        relief=(samples[j*(n+1)+i]/255-.5)*min(.18,h)*edge if samples else 0
        return relief
    for j in range(n+1):
        for i in range(n+1):
            x=-w/2+w*i/n;z=-d/2+d*j/n
            y=height_at(i,j)
            left=max(0,i-1);right=min(n,i+1);back=max(0,j-1);front=min(n,j+1)
            dx=(height_at(right,j)-height_at(left,j))/(w*(right-left)/n)
            dz=(height_at(i,front)-height_at(i,back))/(d*(front-back)/n)
            normal=normalize([-dx,1,-dz]);tangent=normalize([1,dx,0])
            handed=1 if sum(a*b for a,b in zip(cross(normal,tangent),[0,dz,1]))>=0 else -1
            positions.extend([x,y,z]);normals.extend(normal);uvs.extend([i/n,j/n]);tangents.extend(tangent+[handed])
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i;b=a+1;c=a+n+1;d0=c+1
            indices.extend([a,c,d0,a,d0,b])
    count=len(positions)//3
    pos=attr(positions,'VEC3',count,[min(positions[i::3]) for i in range(3)],[max(positions[i::3]) for i in range(3)])
    norm=attr(normals,'VEC3',count)
    uv=attr(uvs,'VEC2',count)
    tangent=attr(tangents,'VEC4',count)
    idx=len(access);access.append({'bufferView':view(struct.pack('<'+'H'*len(indices),*indices),34963),'componentType':5123,'count':len(indices),'type':'SCALAR'})
    for kind in ('basecolor','normal','roughness'):
        data=(ROOT/entry['maps'][kind]['path']).read_bytes()
        if kind=='roughness':
            with Image.open(io.BytesIO(data)) as im:
                g=im.convert('L'); packed=Image.merge('RGB',(Image.new('L',g.size,255),g,Image.new('L',g.size,0))); out=io.BytesIO();packed.save(out,format='JPEG',quality=92,subsampling=0);data=out.getvalue()
        images.append({'bufferView':view(data),'mimeType':'image/jpeg'})
    blob.extend(b'\0'*((-len(blob))%4))
    doc={'asset':{'version':'2.0','generator':'DEV2 photo PBR candidate'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':pos,'NORMAL':norm,'TEXCOORD_0':uv,'TANGENT':tangent},'indices':idx,'material':0}]}],'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2},'metallicFactor':0,'roughnessFactor':1},'normalTexture':{'index':1,'scale':1}}],'textures':[{'source':i,'sampler':0} for i in range(3)],'samplers':[{'wrapS':10497,'wrapT':10497,'magFilter':9729,'minFilter':9987}],'images':images,'buffers':[{'byteLength':len(blob)}],'bufferViews':views,'accessors':access}
    if water:
        mat=doc['materials'][0];mat.update(alphaMode='BLEND',doubleSided=True)
        mat['pbrMetallicRoughness'].update(baseColorFactor=[1,1,1,0.65 if not vertical else 0.82],roughnessFactor=0.2)
    raw=json.dumps(doc,separators=(',',':')).encode();raw+=b' '*((-len(raw))%4)
    out=b'glTF'+struct.pack('<II',2,28+len(raw)+len(blob))+struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(blob),b'BIN\0')+blob
    dest=ROOT/tile/'candidate.glb';dest.write_bytes(out)
    return {'tileId':tile,'path':str(dest.relative_to(ROOT)),'bytes':len(out),'sha256':hashlib.sha256(out).hexdigest(),'approved':False,'geometry':'registered-surface-grid','vertices':count,'triangles':len(indices)//3,'heightSource':'photographic-displacement' if samples else ('water-profile' if water else 'missing-displacement'),'geometryQualityApproved':False}
def main():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    results=[build(e) for e in manifest['entries']]
    (ROOT/'glb-manifest.json').write_text(json.dumps(results,indent=2))
    print('GLB candidates:',len(results))
if __name__=='__main__':main()
