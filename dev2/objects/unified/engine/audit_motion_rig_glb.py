#!/usr/bin/env python3
"""Read-only, fail-closed GLB skeleton compatibility audit for DEV2 candidates.
Usage: python3 audit_motion_rig_glb.py commander.glb candidate.glb [...]
Does not approve, retarget, modify or register animations.
"""
import json
import struct
import sys

def glb(path):
    with open(path, 'rb') as stream:
        data=stream.read()
    if len(data)<20 or data[:4]!=b'glTF' or struct.unpack_from('<I',data,4)[0]!=2:
        raise ValueError(f'{path}: not GLB 2')
    total=struct.unpack_from('<I',data,8)[0]
    if total!=len(data):
        raise ValueError(f'{path}: invalid length')
    offset=12
    while offset+8<=len(data):
        length,kind=struct.unpack_from('<II',data,offset)
        offset+=8
        if offset+length>len(data):
            raise ValueError(f'{path}: truncated chunk')
        if kind==0x4e4f534a:
            return json.loads(data[offset:offset+length])
        offset+=length
    raise ValueError(f'{path}: missing JSON')

def joints(doc):
    nodes=doc.get('nodes',[])
    skins=doc.get('skins',[])
    if not skins:
        raise ValueError('no skin')
    result=[]
    for skin in skins:
        names=[nodes[i].get('name','') for i in skin['joints']]
        if not all(names) or len(set(names))!=len(names):
            raise ValueError('missing or duplicated joint names')
        result.append(names)
    return result

def audit(master,candidates):
    base=joints(glb(master))
    reports=[]
    for path in candidates:
        candidate=glb(path)
        skin=joints(candidate)
        names={a.get('name') for a in candidate.get('animations',[])}
        # Exact skin ordering and names is a necessary, not sufficient, condition.
        match=skin==base
        reports.append({'path':path,'sameJointNamesAndOrder':match,
                        'animationNames':sorted(x for x in names if x),
                        'status':'further_rest_pose_bind_matrix_and_playback_review_required' if match else 'incompatible_skin'})
    return {'approved':False,'usableInViewer':False,'reports':reports}

if __name__=='__main__':
    if len(sys.argv)<3:
        raise SystemExit('usage: audit_motion_rig_glb.py commander.glb candidate.glb [...]')
    try:
        result=audit(sys.argv[1],sys.argv[2:])
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if not all(x['sameJointNamesAndOrder'] for x in result['reports']):
            raise SystemExit(2)
    except (ValueError,IndexError,KeyError,struct.error) as exc:
        raise SystemExit(str(exc))
