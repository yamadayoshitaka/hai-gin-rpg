"""Fail-closed rebuild gate; candidate list can be inspected, never placed or published as completed."""
import argparse,json,re,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root,release):
    rows=read(root/'registry.json')['items'];ids={x['id']:x for x in rows}
    assert len(ids)==len(rows),'duplicate object IDs'
    assert not any(re.match(r'MAP_TILE_(SEAMLESS|PHOTO)_',x) or x=='MAP_ASSY_ROCK_PASSAGE_001' for x in ids),'retired terrain still registered'
    recipes=read(root/'unified/engine/nature/recipes.json')['items']
    new=[x for x in rows if x.get('generationRecipeKey')]
    assert len(new)==len(recipes) and {x['generationRecipeKey'] for x in new}=={x['key'] for x in recipes},'incomplete generation coverage'
    # Both accepted tree assets remain the original verified 3 LODs. Check all registered approved vegetation LOD bytes.
    trees=[x for x in rows if x.get('sourceGenerator','').endswith('build_branching_trees_blender.py')]
    assert len(trees)==2 and all(x['status']=='approved' and x['approved'] for x in trees),'adopted trees removed or deapproved'
    if release:
        pending=[x['id'] for x in new if not (x.get('status')=='approved' and x.get('approved') is True and x.get('active') is True and x.get('visualReview')=='accepted' and x.get('visualEvidence'))]
        if pending:
            print('PENDING_VISUAL_APPROVAL: '+', '.join(pending),file=sys.stderr)
            print('ACTION: review each candidate in the object list and individual 3D viewer; never bypass the approval gate.',file=sys.stderr)
    for x in new+trees:
        levels=x.get('lodModels') if x['status']=='approved' else x.get('candidateLodModels')
        assert levels and set(levels)=={'near','mid','far'},x['id']
        counts=[]
        for level in ('near','mid','far'):
            row=levels[level]
            rel=row['repoPath'].removeprefix('dev2-modules/objects/')
            path=(root/rel).resolve()
            assert path.is_relative_to(root.resolve()) and path.is_file() and sha(path)==row['sha256'],x['id']+' '+level
            counts.append(row['triangles'])
        assert counts[0]>counts[1]>counts[2]>0,x['id']
        if x in new:
            meta=read(root/x['candidateMetadata'])
            assert meta['validation']['errors']==meta['validation']['warnings']==0 and meta['cyclesRendered'] is True
            for level,path in x['reviewImages'].items():
                p=(root/path).resolve()
                assert p.is_relative_to(root.resolve()) and p.is_file()
            if release:
                assert x['status']=='approved' and x['approved'] is True and x['active'] is True and x.get('visualReview')=='accepted' and x.get('visualEvidence'),x['id']+' visual approval missing'
                evidence=x['visualEvidence']
                criteria={'geometry','material','lighting','seams','lod','collision','performance'}
                assert isinstance(evidence,dict) and evidence.get('actor') and evidence.get('observations','').strip()
                assert evidence.get('revisionId')==x.get('candidateRevision')==x.get('activeRevision')==levels['near']['sha256']
                assert set(evidence.get('checks',{}))==criteria and all(evidence['checks'][k] is True for k in criteria)
                assert set(x['reviewImages'])=={'near','mid','far'}
                assert evidence.get('reviewImageSha256')=={level:sha(root/path) for level,path in x['reviewImages'].items()}
                assert all(levels[k]['sha256']==x['candidateLodModels'][k]['sha256'] for k in levels),'reviewed runtime digest mismatch' 
    hierarchy=read(root/'map-studio/world-hierarchy.json')
    layout=[n['layoutPath'] for n in hierarchy['nodes'] if n.get('layoutPath')]
    assert len(layout)==1,'multiple 2D map sources'
    assert re.fullmatch(r'[\w-]+\.json',layout[0]),'invalid map path'
    field=read(root/'map-studio'/layout[0])
    assert not list((root/'map-studio').glob('erindor-area-*.json')) and not list((root/'map-studio').glob('erindor-sector-*.json')) and not (root/'map-studio/erindor-layout.json').exists(),'old layouts remain'
    for p in field['placements']:
        row=ids[p['assetId']]
        assert row.get('status')=='approved' and row.get('approved') is True and row.get('active') is not False, 'unapproved 2D placement'
    if release:
        assert field['placements'],'single 2D map not yet populated'
        assert all(any(p['assetId']==x['id'] for p in field['placements']) for x in trees),'accepted trees absent from placement'
    print('PASS:',len(new),'verified nature candidates;',len(trees),'protected tree assets; 2D',len(field['placements']),'approved placements')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--release',action='store_true');p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args()
    verify(a.root,a.release)
