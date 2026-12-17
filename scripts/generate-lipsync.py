"""Convert VOICEVOX query timing to approximate Japanese viseme segments."""
import argparse,json,wave,math
from pathlib import Path

def timeline(query,duration):
    speed=float(query.get("speedScale",1))
    if not math.isfinite(speed) or speed<=0: raise ValueError("Invalid speed")
    segments=[]; t=0.0
    def add(shape,length):
        nonlocal t
        length=float(length or 0)
        if not math.isfinite(length) or length<0: raise ValueError("Invalid duration")
        if length:
            segments.append({"start":t,"end":t+length,"viseme":shape});t+=length
    add("closed",query.get("prePhonemeLength",0))
    for phrase in query.get("accent_phrases",[]):
        for mora in [*phrase.get("moras",[]),*([phrase["pause_mora"]] if phrase.get("pause_mora") else [])]:
            consonant=mora.get("consonant")
            vowel=mora.get("vowel","")
            shape=vowel.lower() if vowel.lower() in ("a","i","u","e","o") else "closed"
            add("closed" if consonant in ("m","p","b") else shape,float(mora.get("consonant_length") or 0)/speed)
            add(shape,float(mora.get("vowel_length") or 0)/speed)
    add("closed",query.get("postPhonemeLength",0))
    if not t or duration<=0: raise ValueError("Empty timeline")
    ratio=duration/t
    for s in segments:
        s["start"]=round(s["start"]*ratio,6);s["end"]=round(s["end"]*ratio,6)
    segments[-1]["end"]=duration
    return {"schemaVersion":1,"duration":duration,"timing":"estimatedFromQueryScaledToWav","transitionSeconds":0.035,"segments":segments,"endViseme":"closed"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);a=p.parse_args()
    root=Path(a.input)
    for queryfile in sorted(root.glob("*.query.json")):
        stem=queryfile.name.removesuffix(".query.json")
        with wave.open(str(root/(stem+".wav")),"rb") as w:
            duration=w.getnframes()/w.getframerate()
        result=timeline(json.loads(queryfile.read_text(encoding="utf-8")),duration)
        (root/(stem+".lipsync.json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
