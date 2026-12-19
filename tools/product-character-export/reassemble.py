from pathlib import Path
import gzip, hashlib, json, struct
root=Path('assets/product-game/intake')
manifest=json.loads((root/'manifest.json').read_text())
for id, entry in manifest['characters'].items():
    folder=root/id
    parts=sorted(folder.glob('part-*.gzpart'))
    assert [p.name for p in parts]==[f'part-{i:03d}.gzpart' for i in range(entry['parts'])],id
    b=gzip.decompress(b''.join(p.read_bytes() for p in parts))
    assert len(b)==entry['bytes'] and hashlib.sha256(b).hexdigest()==entry['sha256'],id
    magic,v,length=struct.unpack_from('<4sII',b)
    assert (magic,v,length)==(b'glTF',2,len(b)),id
    (folder/'source.glb').write_bytes(b)
    print(id,len(b),entry['sha256'])
