#!/usr/bin/env python3
"""Generate unapproved 16 compact GLB terrain candidates using Python stdlib only.
No source artwork is implied; these are geometric prototypes for review.
"""
import json,math,struct,argparse
from pathlib import Path
MATERIALS=['grass','meadow','flower_grass','forest_floor','clover','dry_soil','dark_soil','rock','moss_rock','moss','boulders','sand','gravel','pebbles','snow','dirty_snow']
def height(x,z,shape):
    wave=.22*math.sin(x*.6)*math.cos(z*.52)+.12*math.sin(x*1.4+z*.5)
    if shape=='river':
        channel=math.exp(-((x-.6*math.sin(z*.45))/1.6)**4)
        return -z*.13+wave*.45-1.5*channel
    if shape=='cliff':return wave+1.6*math.tanh(x*2)
    if shape=='flat':return 0.0
    return -z*.13+wave
# Material relief fades at tile edges to preserve the shared base surface.
RELIEF = {
    'grass':(.035,2.1),'meadow':(.065,1.5),'flower_grass':(.055,2.4),
    'forest_floor':(.13,1.3),'clover':(.025,2.8),'dry_soil':(.08,2.2),
    'dark_soil':(.06,1.8),'rock':(.32,1.1),'moss_rock':(.26,1.4),
    'moss':(.045,2.0),'boulders':(.48,.8),'sand':(.075,1.1),
    'gravel':(.09,3.0),'pebbles':(.07,3.5),'snow':(.11,.7),'dirty_snow':(.09,1.5)
}
# Canonical dry-ground tiles. Water, waterfall and lava need their dedicated
# registered runtime/assembly, not an invented static ground substitute.
RELIEF.update({
    'soil':(.085,1.9),'cobblestone':(.025,3.0),
    'ice':(.018,1.0),'mud':(.09,1.5),
    'flower_meadow':(.055,2.4),'wasteland':(.19,1.3),
    'cliff':(.38,.9)
})
NON_GROUND={'river','waterfall','shallows','lava'}

def surface_height(x,z,shape,material):
    amplitude,freq=RELIEF[material]
    edge=max(0.,min(1.,(2-max(abs(x),abs(z)))/.5))
    edge=edge*edge*(3-2*edge)
    detail=(math.sin(x*freq+math.sin(z*.73))*math.cos(z*freq*.83)
            +.35*math.sin(x*freq*2.1+z*freq*1.7))
    # All prototype edges meet at zero height; the 2D terrain compiler owns actual slopes.
    return edge*(height(x,z,shape)+amplitude*detail)

def generate(path,material,shape='slope',segments=24):
    if material not in RELIEF or shape not in ('flat','slope','cliff','river') or not 4<=segments<=128:raise ValueError('invalid candidate settings')
    verts=[];uvs=[];indices=[];normals=[];n=segments
    for j in range(n+1):
        z=(j/n-.5)*4
        for i in range(n+1):
            x=(i/n-.5)*4
            verts.extend((x,surface_height(x,z,shape,material),z));uvs.extend((i/n,j/n))
            e=.01
            dx=(surface_height(x+e,z,shape,material)-surface_height(x-e,z,shape,material))/(2*e)
            dz=(surface_height(x,z+e,shape,material)-surface_height(x,z-e,shape,material))/(2*e)
            length=math.sqrt(dx*dx+1+dz*dz)
            normals.extend((-dx/length,1/length,-dz/length))
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i;b=a+1;c=a+n+1;d=c+1
            indices.extend((a,c,b,b,c,d))
    vertex_bytes=struct.pack('<%sf'%len(verts),*verts)
    uv_bytes=struct.pack('<%sf'%len(uvs),*uvs)
    index_bytes=struct.pack('<%sI'%len(indices),*indices)
    normal_bytes=struct.pack('<%sf'%len(normals),*normals)
    blob=vertex_bytes+uv_bytes+index_bytes+normal_bytes
    mins=[min(verts[k::3]) for k in range(3)];maxs=[max(verts[k::3]) for k in range(3)]
    doc={'asset':{'version':'2.0','generator':'SILVER REIGN DEV2 procedural candidate (unapproved)'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':material+'_'+shape}],'meshes':[{'primitives':[{'attributes':{'POSITION':0,'TEXCOORD_0':1,'NORMAL':3},'indices':2,'mode':4}]}],'buffers':[{'byteLength':len(blob)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(vertex_bytes),'target':34962},{'buffer':0,'byteOffset':len(vertex_bytes),'byteLength':len(uv_bytes),'target':34962},{'buffer':0,'byteOffset':len(vertex_bytes)+len(uv_bytes),'byteLength':len(index_bytes),'target':34963}],'accessors':[{'bufferView':0,'componentType':5126,'count':len(verts)//3,'type':'VEC3','min':mins,'max':maxs},{'bufferView':1,'componentType':5126,'count':len(uvs)//2,'type':'VEC2'},{'bufferView':2,'componentType':5125,'count':len(indices),'type':'SCALAR'}]}
    doc['bufferViews'].append({'buffer':0,'byteOffset':len(vertex_bytes)+len(uv_bytes)+len(index_bytes),'byteLength':len(normal_bytes),'target':34962})
    doc['accessors'].append({'bufferView':3,'componentType':5126,'count':len(normals)//3,'type':'VEC3'})
    j=json.dumps(doc,separators=(',',':')).encode();j+=b' ' *((-len(j))%4)
    blob+=b'\0'*((-len(blob))%4)
    out=b'glTF'+struct.pack('<II',2,12+8+len(j)+8+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+blob
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(out)
    return {'material':material,'shape':shape,'glb':path.name,'bytes':len(out),'approved':False,'geometryStatus':'procedural-candidate','vertices':len(verts)//3,'triangles':len(indices)//3}
def validate_glb(path):
    raw=Path(path).read_bytes()
    if raw[:4]!=b'glTF' or struct.unpack_from('<I',raw,8)[0]!=len(raw):
        raise ValueError('invalid GLB header/length')
    json_len,kind=struct.unpack_from('<I4s',raw,12)
    if kind!=b'JSON':raise ValueError('missing JSON chunk')
    doc=json.loads(raw[20:20+json_len])
    primitive=doc['meshes'][0]['primitives'][0]
    if not {'POSITION','NORMAL','TEXCOORD_0'}<=set(primitive['attributes']):
        raise ValueError('missing geometry attributes')
    views=doc['bufferViews']
    for view in views:
        if view['byteOffset']+view['byteLength']>doc['buffers'][0]['byteLength']:
            raise ValueError('buffer view outside binary')
    # Verify that the first triangle faces the declared upward vertex normals.
    # A reversed winding makes ground invisible under back-face culling.
    accessors=doc['accessors'];attrs=primitive['attributes']
    pos=accessors[attrs['POSITION']];idx=accessors[primitive['indices']]
    if pos['componentType']!=5126 or pos['type']!='VEC3' or idx['componentType']!=5125:
        raise ValueError('unexpected position/index encoding')
    bin_start=20+json_len
    bin_length,bin_kind=struct.unpack_from('<I4s',raw,bin_start)
    if bin_kind!=b'BIN\0' or bin_start+8+bin_length!=len(raw):
        raise ValueError('invalid BIN chunk')
    binary=raw[bin_start+8:]
    pv=views[pos['bufferView']];iv=views[idx['bufferView']]
    pbase=pv.get('byteOffset',0)+pos.get('byteOffset',0)
    ibase=iv.get('byteOffset',0)+idx.get('byteOffset',0)
    if idx['count']<3 or idx['count']%3 or pos['count']<3:
        raise ValueError('incomplete triangle geometry')
    if pbase+12*pos['count']>len(binary) or ibase+4*idx['count']>len(binary):
        raise ValueError('truncated triangle geometry')
    positions=[struct.unpack_from('<3f',binary,pbase+12*i) for i in range(pos['count'])]
    for offset in range(0,idx['count'],3):
        a,b,c=struct.unpack_from('<3I',binary,ibase+4*offset)
        if max(a,b,c)>=pos['count']:
            raise ValueError('triangle index out of bounds')
        p,q,s=positions[a],positions[b],positions[c]
        ux,uz=q[0]-p[0],q[2]-p[2]
        vx,vz=s[0]-p[0],s[2]-p[2]
        if uz*vx-ux*vz<=1e-10:
            raise ValueError('inverted or degenerate ground triangle winding')
    return True

def registered_tiles(registry_path):
    """Read only live canonical map-tile records; never revive retired candidates."""
    registry=json.loads(Path(registry_path).read_text(encoding='utf-8'))
    seen=set()
    for item in registry['items']:
        if item.get('categoryId')!='map_tile' or item.get('active') is False or item.get('status') not in ('registered','candidate'):
            continue
        tile=item.get('tileId')
        if not tile or not item.get('id') or tile in seen:
            continue
        seen.add(tile)
        yield item

def main():
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--segments',type=int,default=24);p.add_argument('--registry',help='Canonical registry.json (candidate-only output)');args=p.parse_args()
    folder=Path(args.output);entries=[]
    if args.registry:
        for item in registered_tiles(args.registry):
            tile=item['tileId']
            # Unsupported types must not be substituted with a misleading legacy material.
            if tile in NON_GROUND or tile not in RELIEF:
                entries.append({'objectId':item['id'],'tileId':tile,'status':'requires-dedicated-generator' if tile in NON_GROUND else 'unsupported','approved':False})
                continue
            result=generate(folder/(tile+'.glb'),tile,shape='cliff' if tile=='cliff' else 'flat',segments=args.segments)
            validate_glb(folder/(tile+'.glb'))
            result.update({'objectId':item['id'],'tileId':tile,'status':'candidate','sourceRegistry':str(args.registry)})
            entries.append(result)
    else:
        for m in MATERIALS:entries.append(generate(folder/(m+'.glb'),m,segments=args.segments))
    (folder/'manifest.json').write_text(json.dumps({'schemaVersion':1,'status':'unapproved','entries':entries},indent=2)+'\n')
if __name__=='__main__':main()
