"""Validate current DEV2 canonical registry; never require removed legacy candidates."""
import json, struct, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]
rows=json.loads((root/'registry.json').read_text(encoding='utf-8'))['items']
assert rows and len(rows)==len({x['id'] for x in rows}), 'empty/duplicate registry'
for item in rows:
    ident=item['id']
    if item.get('categoryId')=='map_tile' and item.get('status')=='candidate':
        assert item.get('approved') is False and item.get('viewerEnabled') is True, ident
        # Inactive revision candidates are review-only; never activate them for 2D placement.
        if ident.endswith('_REVISION'):
            assert item.get('active') is False, ident
            # Failed visual reviews must retain immutable evidence. A recorded
            # rejection is not an approval and never permits 2D placement.
            evidence=item.get('qualityReview', {}).get('evidence')
            review=item.get('visualReview')
            if review=='pending':
                assert evidence is None, ident
            elif review=='rejected':
                assert (isinstance(evidence,dict) and evidence.get('result')=='rejected') or (evidence is None and isinstance(item.get('qualityReview',{}).get('rejectionReason'),str) and len(item['qualityReview']['rejectionReason'].strip())>=20 and item.get('photorealRevisionCycle')==5), ident
                assert item.get('approved') is False and item.get('registrationReady') is False, ident
                assert item.get('photorealRevisionCycle',0)<=item.get('photorealRevisionLimit',5), ident
            else:
                raise AssertionError(f'{ident}: invalid unapproved revision review state {review}')
        # Newly registered CC0 candidates are also inactive until full photoreal review.
        # Old prototypes may still carry active=True; neither is 2D-placeable.
        assert item.get('registrationReady') is not True, ident
        asset=(root/item['candidateModel']).resolve()
        metadata=(root/item['candidateMetadata']).resolve()
        assert asset.is_relative_to(root) and metadata.is_relative_to(root), ident
        data=asset.read_bytes()
        assert len(data)>=12 and data[:4]==b'glTF', ident
        assert struct.unpack('<II',data[4:12])==(2,len(data)), ident
        digest=hashlib.sha256(data).hexdigest()
        info=json.loads(metadata.read_text())
        if ident.startswith('NATURE_TREE_VOLUMETRIC_') and ident.endswith('_CANDIDATE'):
            # Tree prototypes use their own evidence schema, never a legacy revision record.
            assert item.get('registrationReady') is False and item.get('visualReview')=='pending', ident
            assert item.get('qualityReview',{}).get('photorealistic') is False, ident
            assert info.get('species') in ('broadleaf','conifer'), ident
            assert info.get('dimensions')==item.get('dimensions'), ident
            assert info.get('approved') is False and info.get('photorealismVerified') is False, ident
            pbr=info.get('pbrEvidence')
            assert pbr is None or pbr.get('pbrVerified') is False, ident
            assert info.get('cyclesEvidence') is None, ident
            assert 0 < info.get('triangles',0) <= 20000, ident
            assert {'NO_LICENSED_PHOTO_PBR','NO_MOBILE_PERFORMANCE_TEST'}.issubset(info.get('qualityBlockers',[])), ident
            if item.get('candidateRevision'):
                assert digest==item['candidateRevision'], ident
        else:
            assert digest==item['candidateRevision'], ident
            assert info['approved'] is False and info['validation']['errors']==info['validation']['warnings']==0, ident
    elif item.get('categoryId')=='map_tile' and (item.get('assetType')=='vegetation' or item.get('generationRecipeKey')):
        assert item.get('approved') is True and item.get('active') is True, ident
        assert item.get('surface',{}).get('repoPath')==item.get('lodModels',{}).get('near',{}).get('repoPath'), ident
        for level in ('near','mid','far'):
            entry=item['lodModels'][level]
            path=entry['repoPath']
            assert path.startswith('dev2-modules/objects/'), (ident,level,path)
            asset=(root/path.removeprefix('dev2-modules/objects/')).resolve()
            assert asset.is_relative_to(root) and asset.is_file(), asset
            data=asset.read_bytes()
            assert len(data)>=12 and data[:4]==b'glTF', asset
            assert struct.unpack('<II',data[4:12])==(2,len(data)), asset
            assert hashlib.sha256(data).hexdigest()==entry['sha256'], (ident,level)
    elif item.get('categoryId')=='map_tile':
        assert item.get('approved') is True, ident
        for field,magic in (('surface',b'glTF'),('texture',b'RIFF')):
            path=item.get(field,{}).get('repoPath','')
            # Vegetation GLBs carry their PBR materials internally; a separate WEBP is optional.
            if field=='texture' and item.get('assetType')=='vegetation' and not path:
                continue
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
