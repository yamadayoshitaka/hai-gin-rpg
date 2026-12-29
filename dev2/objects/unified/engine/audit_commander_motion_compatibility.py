#!/usr/bin/env python3
"""Audit existing DEV2 commander GLB against five diagnostic motion candidates.
Read-only: never edits the character or marks a motion approved.
"""
import argparse, json, struct
from pathlib import Path

MOTIONS=("fall","land","down","recover","swim")
def read_glb(path):
    raw=path.read_bytes()
    if len(raw)<20 or raw[:4]!=b"glTF" or struct.unpack_from("<II",raw,4)!=(2,len(raw)):
        raise ValueError(f"{path}: invalid GLB v2")
    length,kind=struct.unpack_from("<II",raw,12)
    if kind!=0x4e4f534a or 20+length>len(raw):
        raise ValueError(f"{path}: missing JSON chunk")
    return json.loads(raw[20:20+length])

def inspect(path):
    doc=read_glb(path)
    nodes=doc.get("nodes",[])
    joints={nodes[i].get("name",f"node_{i}") for skin in doc.get("skins",[]) for i in skin.get("joints",[])}
    clips={a.get("name",""):len(a.get("channels",[])) for a in doc.get("animations",[])}
    return joints,clips

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--commander",type=Path,required=True)
    p.add_argument("--candidates",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    target,existing=inspect(a.commander)
    result={"commander":str(a.commander),"commanderJointCount":len(target),"existingClips":existing,"motions":{},"safeToAutoMerge":False}
    for name in MOTIONS:
        file=a.candidates/f"{name}_motion_candidate.glb"
        if not file.exists():
            result["motions"][name]={"status":"missing_candidate"};continue
        joints,clips=inspect(file)
        shared=sorted(joints & target)
        result["motions"][name]={"status":"already_present" if existing.get(name,0)>0 else "requires_retarget",
            "candidateClipChannels":clips.get(name,0),"candidateJointCount":len(joints),
            "matchingJointCount":len(shared),"matchingJointNames":shared,
            "targetJointCount":len(target)}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
