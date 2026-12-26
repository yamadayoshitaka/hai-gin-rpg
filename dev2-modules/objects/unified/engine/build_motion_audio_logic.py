#!/usr/bin/env python3
"""Offline deterministic action/audio logic fixture; NOT a photoreal motion or licensed recording."""
import argparse, json, math, struct, wave
from pathlib import Path

FPS=30
CLIPS={
 "IDLE":{"frames":60,"steps":[]},
 "WALK":{"frames":30,"steps":[7,22]},
 "RUN":{"frames":24,"steps":[5,17]},
 "ATTACK":{"frames":36,"steps":[],"impact":19},
 "DEFEND":{"frames":30,"steps":[]},
 "HIT":{"frames":24,"steps":[]},
}
def wav(path,kind):
    rate=22050
    duration=0.14 if kind=="step" else 0.22
    samples=[]
    for i in range(int(rate*duration)):
        t=i/rate
        env=max(0,1-t/duration)**2
        # Procedural, deterministic test signal; not a realistic recording.
        v=(math.sin(2*math.pi*(110 if kind=="step" else 190)*t)
           +0.25*math.sin(2*math.pi*370*t))*0.27*env
        samples.append(int(max(-1,min(1,v))*32767))
    with wave.open(str(path),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(rate)
        out.writeframes(struct.pack("<"+"h"*len(samples),*samples))
def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    wav(folder/"footstep_test.wav","step")
    wav(folder/"impact_test.wav","impact")
    audio=[
      {"audioId":"FOOTSTEP_TEST","file":"footstep_test.wav","licenseVerified":True,
       "source":"original procedural test tone","realistic":False},
      {"audioId":"IMPACT_TEST","file":"impact_test.wav","licenseVerified":True,
       "source":"original procedural test tone","realistic":False},
    ]
    actions=[]
    for name,info in CLIPS.items():
        events=[{"frame":f,"audioId":"FOOTSTEP_TEST"} for f in info["steps"]]
        if "impact" in info:events.append({"frame":info["impact"],"audioId":"IMPACT_TEST"})
        actions.append({"actionId":name,"clipName":name+"_LOGIC_FIXTURE","fps":FPS,
                        "frames":info["frames"],"animatedJoints":["root","left_leg","right_leg"],
                        "events":events})
    doc={"schema":"dev2-character-action-audio-v1",
         "objectId":"PERSON_LOGIC_FIXTURE_NOT_IN_REGISTRY",
         "approvalState":"candidate","approved":False,"placementAllowed":False,
         "skeleton":{"jointNames":["root","left_leg","right_leg"]},
         "audio":audio,"actions":actions,
         "fixtureOnly":True,"photorealVerified":False,"runtime3DApproved":False}
    (folder/"motion_audio_contract.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for action in actions:
        for event in action["events"]:
            assert 0<=event["frame"]<action["frames"]
            assert event["audioId"] in {a["audioId"] for a in audio}
    print("MOTION_AUDIO_LOGIC_FIXTURE_PASS; UNAPPROVED")
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True)
    build(parser.parse_args().output)
