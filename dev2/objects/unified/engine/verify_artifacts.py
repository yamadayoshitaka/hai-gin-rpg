"""Validate current DEV2 canonical registry; never require removed legacy candidates."""
import json, struct, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]
rows=json.loads((root/'registry.json').read_text(encoding='utf-8'))['items']
assert rows and len(rows)==len({x['id'] for x in rows}), 'empty/duplicate registry'
for item in rows:
    ident=item['id']
    if item.get('categoryId')=='map_tile' and item.get('status')=='candidate':
        assert item.get('approved') is False, ident
        if item.get('assetType') != 'pbr_surface':
            assert item.get('viewerEnabled') is True, ident
        else:
            # Surface-only candidates have no standalone GLB viewer.
            assert item.get('viewerEnabled') is False, ident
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
        if item.get('assetType') not in ('terrain_base','pbr_surface') and item.get('temporaryApproval') is True and item.get('placementReady') is True and item.get('modelAvailability') == 'verified':
            # Temporary map tiles have verified GLB LODs but no legacy candidateMetadata.
            # This does not grant formal photorealistic approval.
            assert item.get('approved') is False and item.get('placementReady') is True, ident
            assert item.get('photorealApproved') is False, ident
            lods=item.get('lodModels')
            assert isinstance(lods,dict) and set(lods)=={'near','mid','far'}, ident
            for level in ('near','mid','far'):
                entry=lods[level]
                path=entry.get('repoPath','')
                assert path.startswith('dev2-modules/objects/') and path.endswith('.glb'), (ident,level)
                physical=(root/path.removeprefix('dev2-modules/objects/')).resolve()
                assert physical.is_relative_to(root) and physical.is_file(), (ident,level)
                raw=physical.read_bytes()
                assert len(raw)>=12 and raw[:4]==b'glTF', (ident,level)
                assert struct.unpack('<II',raw[4:12])==(2,len(raw)), (ident,level)
            continue
        if item.get('assetType') == 'pbr_surface':
            # PBR-only candidates intentionally have no GLB or candidateMetadata.
            # Keep provisional status separate from formal visual approval.
            assert item.get('temporaryApproval') is True and item.get('placementReady') is True, ident
            assert item.get('approved') is False and item.get('photorealApproved') is False, ident
            maps=item.get('pbrMaps',{})
            assert set(maps)=={'baseColor','normal','roughness'}, ident
            for channel,ref in maps.items():
                assert isinstance(ref,str) and ref.startswith('map-tiles/terrain-pbr/'), (ident,channel)
                assert '..' not in ref and ref.endswith(('.png','.webp')), (ident,channel)
                physical=(root/ref).resolve()
                assert physical.is_relative_to(root) and physical.is_file(), (ident,channel)
                raw=physical.read_bytes()
                valid=(len(raw)>=24 and raw[:8]==bytes.fromhex('89504e470d0a1a0a')) if ref.endswith('.png') else (len(raw)>=32 and raw[:4]==b'RIFF' and raw[8:12]==b'WEBP')
                assert valid, (ident,channel)
            continue
        if item.get('assetType') == 'terrain_base':
            # Shared terrain base is a standalone GLB, not a legacy candidate
            # with candidateMetadata. Provisional placement is not approval.
            assert item.get('approved') is False and item.get('photorealApproved') is False, ident
            assert item.get('registrationReady') is False, ident
            ref=item.get('candidateModel','')
            assert isinstance(ref,str) and ref.endswith('.glb') and '..' not in ref, ident
            physical=(root/ref.removeprefix('dev2-modules/objects/')).resolve()
            assert physical.is_relative_to(root) and physical.is_file(), ident
            raw=physical.read_bytes()
            assert len(raw)>=12 and raw[:4]==b'glTF', ident
            assert struct.unpack('<II',raw[4:12])==(2,len(raw)), ident
            continue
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
        elif item.get('researchOnly') is True and ident.startswith('PHOTO_PBR_RESEARCH_'):
            # A second, isolated schema for photographed research previews only.
            # It NEVER satisfies the canonical map's formal photoreal approval.
            assert item.get('approved') is False and item.get('active') is False, ident
            assert item.get('placementAllowed') is False and item.get('registrationReady') is False, ident
            assert item.get('photorealRevisionState')=='isolated_research_not_review_budget_reset', ident
            original=next((x for x in rows if x['id']==item.get('prototypeOf')),None)
            assert original and original.get('approved') is False, ident
            assert original.get('photorealRevisionCycle',0)<=original.get('photorealRevisionLimit',5), ident
            if original['id'] in ('NATURE_REBUILD_ROAD_REVISION','NATURE_REBUILD_ROCK_REVISION'):
                assert original.get('photorealRevisionCycle')==5 and original.get('visualReview')=='rejected', ident
            review=item.get('visualReview')
            quality=item.get('qualityReview') or {}
            assert review in ('pending','rejected'), ident
            assert all(quality.get(x) is False for x in ('photorealistic','geometry','pbrMaterials','seams','mobilePerformance')), ident
            if review=='rejected':
                assert isinstance(quality.get('evidence'),str) and len(quality['evidence'].strip())>=20, ident
            else:
                assert quality.get('evidence') is None, ident
            assert digest==item['candidateRevision'], ident
            assert info.get('approved') is False and info.get('placementAllowed') is False, ident
            assert info.get('registrationReady') is False and info.get('requiresHumanVisualReview') is True, ident
            assert info.get('category') in ('grassland','road','rock','forestfloor') and info.get('pass')==1, ident
            lods=item.get('candidateLodModels')
            assert isinstance(lods,dict) and set(lods)=={'near','mid','far'}, ident
            tri=[]
            for lod in ('near','mid','far'):
                entry=lods[lod]
                path=entry.get('repoPath','')
                assert path.startswith('dev2-modules/objects/') and path.endswith('/'+lod+'.glb'), (ident,lod)
                physical=(root/path.removeprefix('dev2-modules/objects/')).resolve()
                assert physical.is_relative_to(root) and physical.is_file(), (ident,lod)
                raw=physical.read_bytes()
                assert raw[:4]==b'glTF' and struct.unpack('<II',raw[4:12])==(2,len(raw)), (ident,lod)
                assert hashlib.sha256(raw).hexdigest()==entry['sha256'], (ident,lod)
                assert entry['bytes']==len(raw) and isinstance(entry['triangles'],int) and entry['triangles']>0, (ident,lod)
                tri.append(entry['triangles'])
                png=(root/item['reviewImages'][lod]).resolve()
                assert png.is_relative_to(root) and png.is_file(), (ident,lod)
                data_png=png.read_bytes()
                assert len(data_png)>5000 and data_png[:8]==bytes.fromhex('89504e470d0a1a0a'), (ident,lod)
                width,height=struct.unpack('>II',data_png[16:24])
                assert width>=480 and height>=320, (ident,lod)
            assert tri[0]>tri[1]>tri[2], ident
            evidence_path=(root/item['photoInputEvidence']).resolve()
            assert evidence_path.is_relative_to(root) and evidence_path.is_file(), ident
            photo=json.loads(evidence_path.read_text())
            assert photo.get('license')=='CC0-1.0' and photo.get('captureMethod')=='photogrammetry', ident
            assert photo.get('photorealApproved') is False and photo.get('verifiedMetadataOnly') is True, ident
            assert photo.get('sourceUrl')==item.get('materialSource'), ident
            assert set(photo.get('maps',{}))=={'baseColor','normal','roughness'}, ident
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
    elif item.get('categoryId')=='map_tile' and item.get('assetType')=='composite_assy':
        assert item.get('active') is True and item.get('temporaryApproval') is True and item.get('photorealApproved') is False, ident
        definition=item.get('compositeDefinition','')
        assert definition.startswith('unified/engine/assemblies/') and definition.endswith('.json') and '..' not in definition, ident
        assembly=(root/definition).resolve()
        assert assembly.is_relative_to(root) and assembly.is_file(), ident
        assert json.loads(assembly.read_text()), ident
        components=item.get('components')
        assert isinstance(components,list) and len(components)>0, ident
        registered={entry['id']:entry for entry in rows}
        for component in components:
            child=registered.get(component.get('assetId'))
            assert child is not None and child['id']!=ident and (child.get('activeModel') or child.get('candidateModel')), (ident,component)
            assert isinstance(component.get('weight'),(int,float)) and 0<component['weight']<=1, (ident,component)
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
