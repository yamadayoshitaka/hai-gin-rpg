import copy, hashlib, json, pathlib, struct, sys
from product_recovery_motion import MOTIONS

def read(p):
    b=p.read_bytes()
    assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b))
    n,t=struct.unpack_from('<II',b,12)
    assert t==0x4e4f534a
    g=json.loads(b[20:20+n])
    size,kind=struct.unpack_from('<II',b,20+n)
    assert kind==0x004e4942
    return g,b[28+n:28+n+size]

def digest(b): return hashlib.sha256(b).hexdigest()

def main(src,dst):
    candidate=src/'candidate.glb'
    meta=json.loads((src/'candidate-integrity.json').read_text())
    manifest=json.loads((dst/'manifest.json').read_text())
    assert meta['characterId']==manifest['characterId']=='commander-female'
    assert candidate.stat().st_size==meta['bytes'] and digest(candidate.read_bytes())==meta['sha256']
    p=dst/'master.glb'
    old=p.read_bytes()
    assert len(old)==manifest['bytes'] and digest(old)==manifest['sha256']
    g,raw=read(p); s,sraw=read(candidate)
    data=bytearray(raw)
    assert len(g['buffers'])==len(s['buffers'])==1
    names={a['name'] for a in g['animations']}
    assert not names.intersection(MOTIONS)
    nodes={}
    for i,n in enumerate(g['nodes']): nodes.setdefault(n.get('name'),[]).append(i)
    joints={j for skin in g['skins'] for j in skin['joints']}
    def accessor(i):
        a=copy.deepcopy(s['accessors'][i])
        assert 'sparse' not in a
        v=copy.deepcopy(s['bufferViews'][a['bufferView']])
        assert v['buffer']==0
        off=v.get('byteOffset',0)
        data.extend(bytes((-len(data))%4))
        v['byteOffset']=len(data)
        data.extend(sraw[off:off+v['byteLength']])
        a['bufferView']=len(g['bufferViews'])
        g['bufferViews'].append(v)
        g['accessors'].append(a)
        return len(g['accessors'])-1
    for a in s['animations']:
        if a['name'] not in MOTIONS: continue
        a=copy.deepcopy(a)
        # Blender exports additional TRS channels; recovery bake authors rotations only.
        a['channels']=[ch for ch in a['channels'] if ch['target']['path']=='rotation']
        assert a['channels'], a['name']
        used=sorted({ch['sampler'] for ch in a['channels']})
        remap={old:new for new,old in enumerate(used)}
        a['samplers']=[a['samplers'][i] for i in used]
        for ch in a['channels']:
            ch['sampler']=remap[ch['sampler']]
            t=ch['target']; n=s['nodes'][t['node']]
            matches=[i for i in nodes.get(n.get('name'),[]) if i in joints]
            assert len(matches)==1, (n.get('name'),matches)
            target=g['nodes'][matches[0]]
            assert t['path']=='rotation'
            for key,default in [('rotation',[0,0,0,1]),('scale',[1,1,1])]:
                assert all(abs(x-y)<1e-4 for x,y in zip(n.get(key,default),target.get(key,default))), (n.get('name'),key)
            assert 'matrix' not in n and 'matrix' not in target
            t['node']=matches[0]
        for sampler in a['samplers']:
            for key in ('input','output'): sampler[key]=accessor(sampler[key])
        g['animations'].append(a)
    clips=[a['name'] for a in g['animations']]
    assert len(clips)==len(set(clips)) and set(MOTIONS)<=set(clips)
    data.extend(bytes((-len(data))%4))
    g['buffers'][0]['byteLength']=len(data)
    j=json.dumps(g,separators=(',',':')).encode()
    j+=b' '*((-len(j))%4)
    out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(data))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x004e4942)+data
    manifest.update(bytes=len(out),sha256=digest(out),clips=clips,recoveryCandidateSha256=meta['sha256'])
    p.write_bytes(out)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Integrated recovery clips:',len(MOTIONS))
if __name__=='__main__': main(*map(pathlib.Path,sys.argv[1:]))
