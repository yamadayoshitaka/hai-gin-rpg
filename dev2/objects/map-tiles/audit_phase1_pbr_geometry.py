#!/usr/bin/env python3
"""Fail-closed semantic geometry audit for PBR trials; never grants approval."""
import argparse,json,struct,math
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--input',type=Path,required=True)
p.add_argument('--backlog',type=Path,required=True)
p.add_argument('--lane',required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
manifest=json.loads((a.input/'manifest.json').read_text())
tasks=[t for t in json.loads(a.backlog.read_text())['tasks'] if t['lane']==a.lane]
assert manifest['approved'] is False and manifest['placementAllowed'] is False
def gltf(path):
    raw=path.read_bytes()
    assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,8)[0]==len(raw)
    assert raw[12:16] and raw[16:20]==b'JSON'
    size=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+size])
report=[]
for task in tasks:
    cid=task['proposedCandidateId']
    items=[x for x in manifest['outputs'] if x['candidateId']==cid]
    assert {x['lod'] for x in items}=={'near','mid','far'},cid
    lod={}
    for item in items:
        doc=gltf(a.input/item['file'])
        meshes=doc.get('meshes',[])
        accessors=doc.get('accessors',[])
        prims=[p for m in meshes for p in m.get('primitives',[])]
        assert prims and doc.get('textures') and doc.get('materials'),cid
        verts=sum(accessors[p['attributes']['POSITION']]['count'] for p in prims)
        tris=sum(accessors[p['indices']]['count']//3 for p in prims if 'indices' in p)
        lod[item['lod']]={'vertices':verts,'triangles':tris,'meshCount':len(meshes),'materialCount':len(doc['materials']),'textureCount':len(doc['textures'])}
    # A surface-only heightfield cannot constitute trees, grass clumps, flowers, guardrails,
    # bridges, waterfalls or rock assemblies, regardless of PBR map quality.
    lane=a.lane
    semantic='surface_only_trial_requires_category_specific_geometry'
    if lane=='vegetation':semantic='missing_individual_plant_volume_and_branch_leaf_structure'
    elif lane=='water':semantic='missing_flowing_water_volume_and_animation'
    elif lane=='road':semantic='missing_roadside_structures_cross_section_and_guardrails'
    elif lane=='relief':semantic='requires_vertical_faces_erosion_and_overhang_evidence'
    elif lane=='detail':semantic='missing_discrete_3d_props'
    elif lane=='transition':semantic='requires_topology_and_seam_continuity_evidence'
    elif lane=='terrain':semantic='requires_surface_displacement_scale_and_tile_seam_evidence'
    report.append({'candidateId':cid,'lane':lane,'lod':lod,'semanticGeometryBlocker':semantic,'humanPhotorealReview':'required','approved':False,'placementAllowed':False,'status':'not_eligible_for_formal_quality_approval'})
a.output.mkdir(parents=True,exist_ok=True)
(a.output/'report.json').write_text(json.dumps({'lane':a.lane,'items':report,'approved':False,'placementAllowed':False},indent=2)+'\n')
print('PBR_SEMANTIC_GEOMETRY_AUDIT',a.lane,len(report))
