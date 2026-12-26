#!/usr/bin/env python3
"""Candidate-only character/action/audio contract validation; never grants approval."""
import argparse
import json
from pathlib import Path

def validate(doc):
    issues=[]
    if doc.get("schema")!="dev2-character-action-audio-v1":
        issues.append("unsupported schema")
    if doc.get("approvalState")!="candidate" or doc.get("approved") is not False:
        issues.append("candidate-only contract cannot approve assets")
    if doc.get("placementAllowed") is not False:
        issues.append("candidate cannot be placed in 2D")
    oid=doc.get("objectId")
    if not isinstance(oid,str) or not oid.strip():
        issues.append("objectId required for object registry first")
    skeleton=doc.get("skeleton",{})
    if not isinstance(skeleton,dict) or not skeleton.get("jointNames"):
        issues.append("skeleton jointNames required")
    joints=set(skeleton.get("jointNames",[]))
    if len(joints)!=len(skeleton.get("jointNames",[])):
        issues.append("duplicate joints")
    actions=doc.get("actions",[])
    audios=doc.get("audio",[])
    if not isinstance(actions,list) or not isinstance(audios,list):
        return issues+["actions/audio must be arrays"]
    ids=[x.get("actionId") for x in actions]
    audioids=[x.get("audioId") for x in audios]
    if not actions or not all(isinstance(i,str) and i for i in ids) or len(ids)!=len(set(ids)):
        issues.append("action IDs missing or duplicated")
    if not all(isinstance(i,str) and i for i in audioids) or len(audioids)!=len(set(audioids)):
        issues.append("audio IDs missing or duplicated")
    audio_by_id={x.get("audioId"):x for x in audios}
    for action in actions:
        aid=action.get("actionId","?")
        fps=action.get("fps")
        frames=action.get("frames")
        if not isinstance(fps,(int,float)) or fps<=0 or not isinstance(frames,int) or frames<2:
            issues.append(f"{aid}: invalid motion timeline")
            continue
        if not action.get("clipName"):
            issues.append(f"{aid}: missing animation clip")
        for joint in action.get("animatedJoints",[]):
            if joint not in joints: issues.append(f"{aid}: unknown joint {joint}")
        for event in action.get("events",[]):
            frame=event.get("frame")
            ref=event.get("audioId")
            if not isinstance(frame,int) or not 0<=frame<frames:
                issues.append(f"{aid}: event frame outside clip")
            if ref not in audio_by_id:
                issues.append(f"{aid}: audio ref not in audio master: {ref}")
            elif audio_by_id[ref].get("licenseVerified") is not True:
                issues.append(f"{aid}: audio license not verified: {ref}")
    return issues

def selftest():
    good={"schema":"dev2-character-action-audio-v1","objectId":"PERSON_CANDIDATE_001",
          "approvalState":"candidate","approved":False,"placementAllowed":False,
          "skeleton":{"jointNames":["root","left_foot"]},
          "audio":[{"audioId":"FOOTSTEP_01","licenseVerified":True}],
          "actions":[{"actionId":"WALK","clipName":"Walk","fps":30,"frames":30,
                      "animatedJoints":["root","left_foot"],
                      "events":[{"frame":8,"audioId":"FOOTSTEP_01"}]}]}
    assert validate(good)==[],validate(good)
    for mutate in (
        lambda x:x.update(approved=True),
        lambda x:x.update(placementAllowed=True),
        lambda x:x["actions"][0]["events"][0].update(frame=30),
        lambda x:x["actions"][0]["events"][0].update(audioId="UNKNOWN"),
        lambda x:x["audio"][0].update(licenseVerified=False),
        lambda x:x["actions"][0].update(animatedJoints=["not_a_joint"]),
    ):
        row=json.loads(json.dumps(good));mutate(row)
        assert validate(row),row
    print("CHARACTER_ACTION_AUDIO_CONTRACT_SELFTEST_PASS; NO_ASSETS_APPROVED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--selftest",action="store_true")
    parser.add_argument("--input",type=Path)
    args=parser.parse_args()
    if args.selftest:selftest()
    if args.input:
        problems=validate(json.loads(args.input.read_text(encoding="utf-8")))
        print(json.dumps({"approved":False,"issues":problems},ensure_ascii=False,indent=2))
        if problems:raise SystemExit(1)
    if not args.selftest and not args.input:parser.error("use --selftest or --input")
