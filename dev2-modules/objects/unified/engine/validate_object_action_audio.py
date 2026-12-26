#!/usr/bin/env python3
"""Read-only object -> action -> timed audio contract audit; never grants approval."""
import argparse,json
from pathlib import Path

def validate(registry,doc):
    errors=[]
    by_id={x.get("id"):x for x in registry.get("items",[])}
    if doc.get("schema")!="dev2-object-action-audio-v1":errors.append("invalid schema")
    if doc.get("approved") is not False or doc.get("placementAllowed") is not False:
        errors.append("fixture must remain unapproved and unplaceable")
    audio={a.get("audioId"):a for a in doc.get("audioMaster",[])}
    actions={a.get("actionId"):a for a in doc.get("actionMaster",[])}
    if len(audio)!=len(doc.get("audioMaster",[])) or len(actions)!=len(doc.get("actionMaster",[])):
        errors.append("duplicate audio/action IDs")
    for a in doc.get("audioMaster",[]):
        if not a.get("licenseVerified") or not a.get("source"):errors.append("unverified audio provenance")
    for a in doc.get("actionMaster",[]):
        aid=a.get("actionId","?")
        duration=a.get("durationSeconds")
        if not isinstance(duration,(int,float)) or duration<=0:errors.append(f"{aid}: invalid duration");continue
        for e in a.get("events",[]):
            t=e.get("atSeconds")
            if not isinstance(t,(int,float)) or t<0 or t>duration:errors.append(f"{aid}: invalid event time")
            if e.get("audioId") not in audio:errors.append(f"{aid}: missing audio reference")
            if e.get("mode") not in ("oneshot","loop_start","loop_stop"):errors.append(f"{aid}: invalid event mode")
        if a.get("loop") and not any(e.get("mode")=="loop_start" for e in a.get("events",[])):
            errors.append(f"{aid}: loop without audio loop start")
    for obj in doc.get("objectBindings",[]):
        oid=obj.get("objectId")
        if oid not in by_id:errors.append(f"{oid}: object not registered")
        elif by_id[oid].get("approved") is not True and obj.get("runtimeEnabled") is not False:
            errors.append(f"{oid}: unapproved object runtime must be disabled")
        for aid in obj.get("actionRefs",[]):
            if aid not in actions:errors.append(f"{oid}: missing action {aid}")
    return errors

def selftest(registry):
    doc={"schema":"dev2-object-action-audio-v1","approved":False,"placementAllowed":False,
         "audioMaster":[{"audioId":"WATER_TEST","licenseVerified":True,"source":"original synthetic"}],
         "actionMaster":[{"actionId":"FLOW","durationSeconds":2,"loop":True,
                          "events":[{"atSeconds":0,"audioId":"WATER_TEST","mode":"loop_start"}]}],
         "objectBindings":[{"objectId":"NATURE_REBUILD_RIVER_REVISION","runtimeEnabled":False,"actionRefs":["FLOW"]}]}
    assert not validate(registry,doc)
    for mutate in (lambda d:d["objectBindings"][0].update(runtimeEnabled=True),
                   lambda d:d["actionMaster"][0]["events"][0].update(atSeconds=4),
                   lambda d:d["objectBindings"][0].update(actionRefs=["UNKNOWN"]),
                   lambda d:d["audioMaster"][0].update(licenseVerified=False),
                   lambda d:d.update(placementAllowed=True)):
        x=json.loads(json.dumps(doc));mutate(x);assert validate(registry,x),x
    print("OBJECT_ACTION_AUDIO_SELFTEST_PASS; NO_APPROVAL")

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--registry",type=Path,required=True)
    ap.add_argument("--input",type=Path);ap.add_argument("--selftest",action="store_true")
    args=ap.parse_args();registry=json.loads(args.registry.read_text())
    if args.selftest:selftest(registry)
    if args.input:
        errors=validate(registry,json.loads(args.input.read_text()))
        print(json.dumps({"approved":False,"errors":errors},ensure_ascii=False,indent=2))
        if errors:raise SystemExit(1)
    if not args.selftest and not args.input:ap.error("specify --input or --selftest")
