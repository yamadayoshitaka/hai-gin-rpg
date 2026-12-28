"""DEV2 asset integrity check; enforce registered active approval for every 2D placement."""
import argparse, json, hashlib, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def assert_placeable_asset(ids, asset_id):
    asset=ids.get(asset_id)
    assert asset is not None, '2D placement requires registered asset: '+asset_id
    temporary=(asset.get('temporaryApproval') is True and asset.get('placementReady') is True and asset.get('active') is True and asset.get('categoryId')=='map_tile' and asset.get('approved') is False and asset.get('photorealApproved') is False and asset.get('modelAvailability')=='verified')
    original_temporary=(asset.get('temporaryApproval') is True and asset.get('categoryId') in ('map_tile','building') and asset.get('status')=='candidate' and asset.get('approved') is False and asset.get('id','').startswith(('NATURE_REBUILD_','NATURE_TREE_','PHOTO_PBR_','NATURE_OAK_','FIELD_GUARDRAIL_')))
    if original_temporary:
        path=asset.get('candidateModel','')
        assert re.fullmatch(r'unified/engine/candidates/[A-Za-z0-9_/-]+[.]glb',path) and '..' not in path.split('/'), 'invalid original candidate path: '+asset_id
        glb=(ROOT/path).resolve()
        assert glb.is_relative_to(ROOT.resolve()) and glb.is_file() and glb.read_bytes()[:4]==b'glTF', 'missing original candidate GLB: '+asset_id
        return
    if temporary:
        lod=asset.get('lodModels') or {}
        for level in ('near','mid','far'):
            path=(lod.get(level) or {}).get('repoPath','')
            assert re.fullmatch(r'dev2-modules/objects/map-tiles/temporary-glb/[A-Za-z0-9_-]+[.]glb',path), 'invalid temporary GLB path: '+asset_id
        return
    assert asset.get('status')=='approved' and asset.get('approved') is True and asset.get('active') is True, '2D placement requires active approved asset: '+asset_id
    if asset.get('categoryId')=='map_tile':
        review=asset.get('qualityReview') or {}
        required=('photorealistic','geometry','pbrMaterials','seams','mobilePerformance')
        assert all(review.get(k) is True for k in required) and isinstance(review.get('evidence'),str) and bool(review['evidence'].strip()), '2D map tile requires evidenced photoreal quality approval: '+asset_id
def verify(root,release=False):
    rows=read(root/'registry.json')['items']; ids={x['id']:x for x in rows}
    assert len(ids)==len(rows),'duplicate object IDs'
    assert not any(re.match(r'MAP_TILE_(SEAMLESS|PHOTO)_',x) or x=='MAP_ASSY_ROCK_PASSAGE_001' for x in ids),'retired terrain still registered'
    recipes=read(root/'unified/engine/nature/recipes.json')['items']
    recipe_keys={x['key'] for x in recipes}
    new=[x for x in rows if x.get('generationRecipeKey')]
    revisions=[x for x in rows if x.get('revisionOfRetiredId')]
    assert {x['generationRecipeKey'] for x in new}.issubset(recipe_keys), 'unknown generation recipe'
    for revision in revisions:
        assert revision['revisionOfRetiredId'] not in ids, 'retired original must not remain registered: '+revision['id']
        assert revision['status']=='candidate' and revision['approved'] is False and revision['active'] is False, 'unreviewed replacement must remain unplaceable: '+revision['id']
        assert revision.get('generationRecipeKey') is None, 'replacement must not duplicate recipe: '+revision['id']
    assert not any(x.get('revisesObjectId') for x in rows), 'old revision reference remains'
    trees=[x for x in rows if x.get('sourceGenerator','').endswith('build_branching_trees_blender.py')]
    assert not trees, 'retired tree model remains registered'
    # Inventory is mutable; validate every surviving candidate rather than historical counts.
    volumetric=[x for x in rows if x['id'].startswith('NATURE_TREE_VOLUMETRIC_')]
    for x in volumetric:
        assert x['status']=='candidate' and x['approved'] is False, x['id']
    for x in new+revisions+trees:
        levels=x.get('lodModels') if x.get('status')=='approved' else x.get('candidateLodModels')
        assert levels and set(levels)=={'near','mid','far'},x['id']
        triangles=[]
        for level in ('near','mid','far'):
            row=levels[level]; rel=row['repoPath'].removeprefix('dev2-modules/objects/')
            path=(root/rel).resolve()
            assert path.is_relative_to(root.resolve()) and path.is_file() and sha(path)==row['sha256'],x['id']+' '+level
            triangles.append(row['triangles'])
        assert triangles[0]>triangles[1]>triangles[2]>0,x['id']
        if x in new or x in revisions:
            meta=read(root/x['candidateMetadata'])
            assert meta['validation']['errors']==meta['validation']['warnings']==0 and meta['cyclesRendered'] is True,x['id']
            for path in x['reviewImages'].values():
                p=(root/path).resolve()
                assert p.is_relative_to(root.resolve()) and p.is_file(),x['id']
    hierarchy=read(root/'map-studio/world-hierarchy.json')
    layout=[n['layoutPath'] for n in hierarchy['nodes'] if n.get('layoutPath')]
    assert len(layout)==1 and re.fullmatch(r'[A-Za-z0-9_-]+[.]json',layout[0]),'invalid single 2D map source'
    field=read(root/'map-studio'/layout[0])
    assert not list((root/'map-studio').glob('erindor-area-*.json')) and not list((root/'map-studio').glob('erindor-sector-*.json')) and not (root/'map-studio/erindor-layout.json').exists(),'old layouts remain'
    for p in field['placements']:
        assert_placeable_asset(ids,p['assetId'])
    print('PASS:',len(new),'verified generated models;',len(trees),'protected trees;',len(field['placements']),'2D placements; formally approved or verified temporary')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--release',action='store_true',help='verify integrity and enforce active approved 2D placements');p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args()
    verify(a.root,a.release)
