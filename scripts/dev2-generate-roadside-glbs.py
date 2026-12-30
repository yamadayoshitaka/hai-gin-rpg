#!/usr/bin/env python3
"""Generate simple registered DEV2 fence and wildflower GLBs using only stdlib."""
import json,struct,base64,pathlib,math,zlib
ROOT=pathlib.Path(__file__).resolve().parents[1]/'dev2/objects/generated'
def glb(asset, parts):
    positions=[];indices=[];materials=[];meshes=[];nodes=[]
    for name,center,size,color in parts:
        x,y,z=center;w,h,d=size
        bevel=min(w,h,d)*.14
        outline=[(-w/2+bevel,-h/2),(w/2-bevel,-h/2),(w/2,-h/2+bevel),(w/2,h/2-bevel),(w/2-bevel,h/2),(-w/2+bevel,h/2),(-w/2,h/2-bevel),(-w/2,-h/2+bevel)]
        v=[(x+u,y+vv,z+zz*d/2) for zz in (-1,1) for u,vv in outline]
        start=len(positions)//3
        positions.extend(t for xyz in v for t in xyz)
        faces=[]
        for j in range(1,7):faces.extend([0,j+1,j,8,8+j,8+j+1])
        for j in range(8):
            k=(j+1)%8
            faces.extend([j,k,8+k,j,8+k,8+j])
        indices.extend(start+i for i in faces)
        materials.append({'name':name,'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':.5 if 'IRON' in asset else 0,'roughnessFactor':.75}})
        meshes.append((start,len(faces),len(materials)-1,name))
    # separate primitives so individual components can later be fractured
    binary=bytearray();views=[];accessors=[];primitives=[]
    images=[];textures=[]
    def add(raw,target):
        while len(binary)%4:binary.append(0)
        offset=len(binary);binary.extend(raw)
        views.append({'buffer':0,'byteOffset':offset,'byteLength':len(raw),'target':target})
        return len(views)-1
    cursor=0
    for start,count,material,name in meshes:
        # every part owns its 8 vertices, with local indices
        xyz=positions[start*3:(start+16)*3]
        iv=indices[cursor:cursor+count]
        cursor+=count
        vi=add(struct.pack('<48f',*xyz),34962)
        ai=len(accessors);accessors.append({'bufferView':vi,'componentType':5126,'count':16,'type':'VEC3','min':[min(xyz[i::3]) for i in range(3)],'max':[max(xyz[i::3]) for i in range(3)]})
        ii=add(struct.pack('<'+str(count)+'H',*(i-start for i in iv)),34963)
        bi=len(accessors);accessors.append({'bufferView':ii,'componentType':5123,'count':count,'type':'SCALAR'})
        # Procedural UV-mapped albedo texture; rough grain/oxidation pattern.
        uv=[(u/w+.5,v/h+.5) for u,v in outline]*2
        ti=add(struct.pack('<32f',*(c for pair in uv for c in pair)),34962)
        ui=len(accessors);accessors.append({'bufferView':ti,'componentType':5126,'count':16,'type':'VEC2'})
        primitives.append({'attributes':{'POSITION':ai,'TEXCOORD_0':ui},'indices':bi,'material':material})
        nodes.append({'name':name,'mesh':len(primitives)-1,'extras':{'fracturePartId':name}})
    def png_rgba(seed,color):
        width=height=32
        def chunk(tag,payload):
            return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload)&0xffffffff)
        rows=[]
        for y in range(height):
            row=bytearray([0])
            for x in range(width):
                grain=math.sin(y*1.7+seed)*.12+math.sin(x*.4+y*.7+seed)*.07
                if 'IRON' in asset: grain=math.sin(x*1.9+y*2.4+seed)*.065
                for c in color[:3]:row.append(max(0,min(255,round(255*c*(1+grain)))))
                row.append(255)
            rows.append(bytes(row))
        return bytes([137,80,78,71,13,10,26,10])+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
    for i,(_,_,_,color) in enumerate(parts):
        img=png_rgba(i,color);view=add(img,None)
        views[view].pop('target',None)
        images.append({'bufferView':view,'mimeType':'image/png'})
        textures.append({'source':i})
        materials[i]['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
        materials[i]['pbrMetallicRoughness']['baseColorTexture']={'index':i}
    obj={'images':images,'textures':textures,'asset':{'version':'2.0','generator':'DEV2 stdlib GLB'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':[{'primitives':[p]} for p in primitives],'materials':materials,'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':accessors}
    js=json.dumps(obj,separators=(',',':')).encode();js+=b' ' *((-len(js))%4)
    binary.extend(b'\0'*((-len(binary))%4))
    output=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binary))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binary),b'BIN\0')+binary
    target=ROOT/asset/'candidate.glb';target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(output)
    (target.parent/'candidate.json').write_text(json.dumps({'assetId':asset,'parts':[p[0] for p in parts],'triangles':len(parts)*28,'status':'procedural_candidate_not_photoreal'},ensure_ascii=False,indent=2))
wood=[.32,.19,.09,1];iron=[.19,.21,.23,1];green=[.24,.43,.13,1];flower=[.8,.72,.95,1]
for asset,color in [('FIELD_WOOD_FENCE_ASSY_V1',wood),('FIELD_IRON_FENCE_ASSY_V1',iron)]:
    parts=[('post-left',(-1.4,.65,0),(.14,1.3,.14),color),('post-right',(1.4,.65,0),(.14,1.3,.14),color)]
    parts +=[(f'rail-{i}',(0,y,0),(2.85,.12,.11),color) for i,y in enumerate((.43,.94))]
    glb(asset,parts)
for asset,c in [('FIELD_WILDFLOWER_WHITE_V1',[.91,.9,.83,1]),('FIELD_WILDFLOWER_YELLOW_V1',[.92,.76,.17,1]),('FIELD_WILDFLOWER_PURPLE_V1',flower)]:
    glb(asset,[('stem',(0,.21,0),(.025,.42,.025),green),('petal-left',(-.09,.44,0),(.2,.035,.14),c),('petal-right',(.09,.44,0),(.2,.035,.14),c),('flower-center',(0,.45,0),(.075,.05,.075),[.9,.62,.12,1])])
print('Generated 5 GLBs under',ROOT)
