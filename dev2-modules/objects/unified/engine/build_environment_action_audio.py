#!/usr/bin/env python3
"""Build candidate-only object action/audio fixture with synthetic WAV sound evidence."""
import argparse,json,math,struct,wave
from pathlib import Path
def sound(path,kind):
    sr=22050;duration=0.35 if kind=="crack" else 1.0
    frames=[]
    for i in range(int(sr*duration)):
        t=i/sr
        noise=((i*1103515245+12345)&65535)/32768-1
        if kind=="water":v=(noise*.12+math.sin(t*2*math.pi*80)*.03)*(.8+.2*math.sin(t*4))
        else:v=noise*.3*(1-t/duration)**2
        frames.append(int(max(-1,min(1,v))*32767))
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes(struct.pack("<"+"h"*len(frames),*frames))
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    sound(out/"water_synthetic.wav","water");sound(out/"crack_synthetic.wav","crack")
    audio=[{"audioId":"WATER_LOOP_TEST","file":"water_synthetic.wav","source":"original procedural fixture","licenseVerified":True,"photorealAudio":False},
           {"audioId":"ROCK_BREAK_TEST","file":"crack_synthetic.wav","source":"original procedural fixture","licenseVerified":True,"photorealAudio":False}]
    actions=[
      {"actionId":"FLOW_WATER_TEST","durationSeconds":1.0,"loop":True,"animationType":"uv_offset",
       "events":[{"atSeconds":0,"audioId":"WATER_LOOP_TEST","mode":"loop_start"}]},
      {"actionId":"BREAK_ROCK_TEST","durationSeconds":0.9,"loop":False,"animationType":"fragment_motion",
       "events":[{"atSeconds":0.28,"audioId":"ROCK_BREAK_TEST","mode":"oneshot"}]},
      {"actionId":"STOP_WATER_TEST","durationSeconds":1.0,"loop":False,"animationType":"uv_stop",
       "events":[{"atSeconds":0,"audioId":"WATER_LOOP_TEST","mode":"loop_stop"}]}
    ]
    bindings=[
      {"objectId":"NATURE_REBUILD_RIVER_REVISION","runtimeEnabled":False,"actionRefs":["FLOW_WATER_TEST","STOP_WATER_TEST"]},
      {"objectId":"NATURE_REBUILD_WATERFALL","runtimeEnabled":False,"actionRefs":["FLOW_WATER_TEST","STOP_WATER_TEST"]},
      {"objectId":"NATURE_REBUILD_ROCK_REVISION","runtimeEnabled":False,"actionRefs":["BREAK_ROCK_TEST"]}
    ]
    doc={"schema":"dev2-object-action-audio-v1","approved":False,"placementAllowed":False,
         "fixtureOnly":True,"photorealVerified":False,"audioMaster":audio,
         "actionMaster":actions,"objectBindings":bindings}
    (out/"environment_action_audio.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
    print("ENVIRONMENT_ACTION_AUDIO_FIXTURE_CREATED_UNAPPROVED")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);build(p.parse_args().output)
