#!/usr/bin/env python3
"""Fail-closed registration of verified DEV2 terrain artifact. No 2D coordinate edits."""
import hashlib, json, pathlib, struct, sys
root=pathlib.Path(sys.argv[1]); repo=pathlib.Path('.')
registry_path=repo/'dev2-modules/objects/registry.json'
registry=json.loads(registry_path.read_text())
items=registry['items']
assert len({x['id'] for x in items})==len(items)
target=next(x for x in items if x['id']=='P1_GRASS_SOIL_V1')
water=next(x for x in items if x['id']=='P1_SOIL_WATER_V1')
water_before=json.dumps(water,sort_keys=True)
assert target['temporaryApproval'] is True and target['approved'] is False and target['photorealApproved'] is False
assert target['collision']['walkable'] is True
out=repo/'dev2-modules/objects/map-tiles/common-terrain-candidates/20261228'
expected=set()
for surface in ('grass','soil'):
    manifest=json.loads((root/surface/'candidate-manifest.json').read_text())
    assert manifest['approved'] is False and manifest['placementReady'] is False
    assert len(manifest['assets'])==16
    for key,asset in manifest['assets'].items():
        src=root/surface/asset['file']
        raw=src.read_bytes()
        assert len(raw)>=20 and struct.unpack('<4sII',raw[:12])==(b'glTF',2,len(raw))
        assert hashlib.sha256(raw).hexdigest()==asset['sha256']
        dest=out/surface/asset['file']
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(raw)
        expected.add(str(dest))
    (out/surface/'candidate-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected.add(str(out/surface/'candidate-manifest.json'))
assert len(expected)==34
# Only the grass composite LOD is promoted; soil candidates remain stored but unreferenced.
def model(lod):
    return str(out/'grass'/('composite-'+lod+'.glb'))
for lod in ('near','mid','far'):
    assert pathlib.Path(model(lod)).is_file()
    target['lodModels'][lod]['repoPath']=model(lod)
target['activeModel']=model('near')
target['candidateModel']=model('near')
target['surface']['repoPath']=model('near')
assert target['temporaryApproval'] is True and target['approved'] is False and target['photorealApproved'] is False
assert json.dumps(water,sort_keys=True)==water_before
registry_path.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n')
print('PASS: 32 GLBs registered, only grass provisional model references changed; soil-water protected')
