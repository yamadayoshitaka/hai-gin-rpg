"""Offline reading candidate generator. Requires fugashi and unidic-lite.
Dictionary overrides are applied longest-first; output always requires review.
"""
import argparse
import json
import re

def generate(text, entries, tagger):
    approved = {}
    for entry in entries:
        if entry.get("status") == "approved" and entry.get("text") and entry.get("reading"):
            approved.setdefault(entry["text"], set()).add(entry["reading"])
    ambiguous = sorted(k for k,v in approved.items() if len(v)>1 and k in text)
    overrides = {k:next(iter(v)) for k,v in approved.items() if len(v)==1}
    pattern = re.compile("("+"|".join(re.escape(k) for k in sorted(overrides,key=len,reverse=True))+")") if overrides else None
    parts = pattern.split(text) if pattern else [text]
    output, unknown = [], []
    for part in parts:
        if part in overrides:
            output.append(overrides[part])
            continue
        for word in tagger(part):
            reading = getattr(word.feature, "kana", None)
            if not reading or reading == "*":
                reading = word.surface
                if re.search(r"[一-龯々A-Za-z0-9]", reading):
                    unknown.append(word.surface)
            output.append(reading)
    return {"text":text,"reading":"".join(output),"ambiguous":ambiguous,"unknown":unknown,"reviewRequired":True}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--dictionary",required=True)
    parser.add_argument("--input",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    from fugashi import Tagger
    from pathlib import Path
    dictionary=json.loads(Path(args.dictionary).read_text(encoding="utf-8"))
    lines=json.loads(Path(args.input).read_text(encoding="utf-8"))
    tagger=Tagger()
    results=[{"dialogueId":line["dialogueId"],**generate(line["text"],dictionary.get("entries",[]),tagger)} for line in lines]
    Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
