"""Original deterministic instrumental loop synthesis; no samples or external APIs."""
import argparse
import hashlib
import json
import math
import pathlib
import random
import re
import wave
from array import array
import sys

RATE = 22050
SCALES = {"major": (0,2,4,5,7,9,11), "minor": (0,2,3,5,7,8,10)}

def render(profile, out):
    ident = profile["id"]
    bpm = float(profile["bpm"])
    if not re.fullmatch(r"[A-Za-z0-9_-]+", ident) or not 40 <= bpm <= 180:
        raise ValueError("Invalid BGM profile")
    scale = SCALES[profile["mode"]]
    rng = random.Random(int.from_bytes(hashlib.sha256(ident.encode()).digest()[:8],"big"))
    beat = 60 / bpm
    bars = 16
    total = round(bars * 4 * beat * RATE)
    mix = array("f",[0]) * total
    root = 48 + rng.randrange(5)
    progression = rng.choice([(0,3,4,0),(0,5,3,4),(0,2,3,4)])
    def note(degree, octave=0):
        q,r = divmod(degree,7)
        return root + scale[r] + 12*(q+octave)
    def add(midi,start,length,volume,kind):
        freq = 440 * 2 ** ((midi-69)/12)
        n = max(1,round(length*RATE))
        offset = round(start*RATE)
        attack = min(n//4,max(1,int(RATE*(0.008 if kind=="pluck" else 0.08))))
        release = min(n//3,max(1,int(RATE*0.12)))
        for j in range(n):
            t=j/RATE
            env=min(1,j/max(1,attack),(n-1-j)/max(1,release))
            phase=2*math.pi*freq*t
            if kind=="pluck":
                val=(math.sin(phase)+0.25*math.sin(phase*2)+0.1*math.sin(phase*3))*math.exp(-t*2)
            elif kind=="bass":
                val=math.sin(phase)+0.12*math.sin(phase*2)
            else:
                val=math.sin(phase)+0.16*math.sin(phase*2+0.1*math.sin(t*5))
            mix[(offset+j)%total]+=val*env*volume
    energetic=profile["mood"] in ("dance","urgent","dramatic","lively")
    quiet=profile["mood"] in ("quiet","sacred","desolate","tense")
    motif=[rng.choice([0,2,4,5,7]) for _ in range(8)]
    for bar in range(bars):
        chord=progression[bar%4]
        start=bar*4*beat
        for degree in (chord,chord+2,chord+4):
            add(note(degree),start,4*beat,0.035 if quiet else 0.05,"pad")
        for b in range(4 if energetic else 2):
            add(note(chord,-1),start+b*(beat if energetic else 2*beat),beat*0.85,0.09,"bass")
        for b in range(8 if energetic else 4):
            step=beat/2 if energetic else beat
            degree=chord+motif[(b+bar//4)%8]
            if quiet and b%2: continue
            add(note(degree,1),start+b*step,step*0.88,0.07,"pluck")
    peak=max(abs(x) for x in mix) or 1
    gain=min(1,0.85/peak)
    pcm=array("h",(round(x*gain*32767) for x in mix))
    if sys.byteorder!="little": pcm.byteswap()
    out.mkdir(parents=True,exist_ok=True)
    path=out/(ident+".wav")
    with wave.open(str(path),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes(pcm.tobytes())
    return {"id":ident,"file":path.name,"durationSeconds":total/RATE,"bpm":bpm,"loop":True,"source":"procedural_original","category":"bgm"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("master",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    a=p.parse_args()
    profiles=json.loads(a.master.read_text(encoding="utf-8"))["profiles"]
    if len({x["id"] for x in profiles})!=len(profiles): raise ValueError("Duplicate BGM IDs")
    inventory=[render(x,a.output) for x in profiles]
    (a.output/"bgm-inventory.json").write_text(json.dumps(inventory,indent=2))
    print("Generated",len(inventory),"original BGM loops")

if __name__=="__main__":
    main()
