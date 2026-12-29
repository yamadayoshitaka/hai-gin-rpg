#!/usr/bin/env python3
"""Fail-closed GLB skeleton preflight before expensive Blender clip generation.
Usage: python preflight_commander_physics.py master.glb
Does not modify source, registry, or approval state.
"""
import json
import struct
import sys
from pathlib import Path

REQUIRED={"spine03","spine04","upperarm01L","upperarm01R",
          "upperleg01L","upperleg01R","lowerleg01L","lowerleg01R"}

def inspect(path):
    raw=Path(path).read_bytes()
    if len(raw)<20 or raw[:4]!=b"glTF":
        raise ValueError("source is not a GLB")
    version,total=struct.unpack_from("<II",raw,4)
    if version!=2 or total!=len(raw):
        raise ValueError("invalid GLB version or declared size")
    length,kind=struct.unpack_from("<II",raw,12)
    if kind!=0x4e4f534a or length<=0 or 20+length>len(raw):
        raise ValueError("invalid JSON chunk")
    doc=json.loads(raw[20:20+length])
    nodes=doc.get("nodes",[])
    skins=doc.get("skins",[])
    if not skins:
        raise ValueError("commander has no skin")
    if not doc.get("meshes"):
        raise ValueError("commander has no mesh")
    all_joints=[]
    for skin in skins:
        joints=skin.get("joints",[])
        if not joints or any(not isinstance(i,int) or i<0 or i>=len(nodes) for i in joints):
            raise ValueError("invalid skin joint index")
        all_joints.append({nodes[i].get("name") for i in joints})
    matches=[j for j in all_joints if REQUIRED.issubset(j)]
    unique_matches={frozenset(j) for j in matches}
    if len(unique_matches)!=1:
        raise ValueError(f"expected one unique compatible skeleton, found {len(unique_matches)}")
    result={"status":"candidate_preflight_only","skins":len(skins),
            "compatibleSkins":len(matches),"uniqueCompatibleSkeletons":len(unique_matches),"requiredBones":sorted(REQUIRED),
            "jointCount":len(matches[0]),"existingAnimations":len(doc.get("animations",[]))}
    print(json.dumps(result,ensure_ascii=False))
    return result

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: preflight_commander_physics.py source.glb")
    inspect(sys.argv[1])
