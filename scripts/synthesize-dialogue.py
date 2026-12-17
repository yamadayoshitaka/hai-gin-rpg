"""Generate approved dialogue WAV files using a locally running VOICEVOX engine."""
import argparse
import json
import re
import urllib.request
import urllib.parse
from pathlib import Path

def post(base, endpoint, params, payload=None):
    url=base.rstrip("/")+"/"+endpoint+"?"+urllib.parse.urlencode(params)
    body=json.dumps(payload).encode("utf-8") if payload is not None else b""
    request=urllib.request.Request(url,data=body,headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(request,timeout=120) as response:
        return response.read()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True)
    parser.add_argument("--registry",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--engine",default="http://127.0.0.1:50021")
    args=parser.parse_args()
    registry=json.loads(Path(args.registry).read_text(encoding="utf-8"))
    lines=json.loads(Path(args.input).read_text(encoding="utf-8"))
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    results=[]
    for line in lines:
        key=line["dialogueId"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+",key):
            raise ValueError("Unsafe dialogue ID")
        reading=line.get("reading","")
        profile=registry["voiceProfiles"].get(line.get("voiceProfileId"),{})
        if line.get("readingApproved") is not True or not reading.strip() or not re.fullmatch(r"[ぁ-ゖァ-ヺー\s、。！？!?…・「」『』（）(),.〜～]+",reading):
            raise ValueError("Approved kana reading required: "+key)
        if profile.get("provider")!="voicevox" or profile.get("licenseVerified") is not True:
            raise ValueError("Verified VOICEVOX profile required: "+key)
        speaker=int(profile["speakerId"])
        settings={**profile,**profile.get("emotionOverrides",{}).get(line.get("emotion","neutral"),{}),**line.get("voiceOverrides",{})}
        query=json.loads(post(args.engine,"audio_query",{"text":reading,"speaker":speaker}))
        for target,source,default,low,high in [("speedScale","speed",1,0.5,2),("volumeScale","volume",1,0,2),("intonationScale","intonation",1,0,2)]:
            query[target]=max(low,min(high,float(settings.get(source,default))))
        query["pitchScale"]=max(-0.15,min(0.15,float(settings.get("pitchSemitones",0))/12))
        wav=post(args.engine,"synthesis",{"speaker":speaker},query)
        if wav[:4]!=b"RIFF" or wav[8:12]!=b"WAVE":
            raise ValueError("Invalid WAV response")
        (out/(key+".wav")).write_bytes(wav)
        (out/(key+".query.json")).write_text(json.dumps(query,ensure_ascii=False),encoding="utf-8")
        results.append({"dialogueId":key,"wav":key+".wav","query":key+".query.json","speakerId":speaker})
    (out/"manifest.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
