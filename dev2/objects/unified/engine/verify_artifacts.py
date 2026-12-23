"""Validate current DEV2 canonical registry; never require removed legacy candidates."""
import json, struct
from pathlib import Path
root=Path(__file__).resolve().parents[2]
rows=json.loads((root/'registry.json').read_text(encoding='utf-8'))['items']
assert rows and len(rows)==len({x['id'] for x in rows}), 'empty/duplicate registry'
for item in rows:
    ident=item['id']
    if item.get('categoryId')=='map_tile':
        assert item.get('approved') is True, ident
        for field,magic in (('surface',b'glTF'),('texture',b'RIFF')):
            path=item.get(field,{}).get('repoPath','')
            assert path.startswith('dev2-modules/objects/'), (ident,field,path)
            asset=root/path.removeprefix('dev2-modules/objects/')
            assert asset.is_file() and asset.stat().st_size>=12, asset
            with asset.open('rb') as f: header=f.read(12)
            assert header[:4]==magic, asset
            if field=='surface':
                assert struct.unpack('<I',header[4:8])[0]==2, asset
                assert struct.unpack('<I',header[8:12])[0]==asset.stat().st_size, asset
            else: assert header[8:12]==b'WEBP', asset
    elif item.get('viewerEnabled') and item.get('candidateModel'):
        asset=root/item['candidateModel']
        assert asset.is_file() and asset.stat().st_size>=12, asset
        with asset.open('rb') as f: assert f.read(4)==b'glTF', asset
print('Verified',len(rows),'current DEV2 objects')
