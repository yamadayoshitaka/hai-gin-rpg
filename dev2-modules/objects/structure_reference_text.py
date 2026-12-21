"""Generic OCR evidence extraction; preserve labels and conflicting values."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

def extract(root):
    dimensions=[]
    parts=[]
    notes=[]
    for path in sorted(Path(root).rglob("classified-panels.json")):
        report=json.loads(path.read_text(encoding="utf-8"))
        for panel in report["panels"]:
            raw=unicodedata.normalize("NFKC",panel.get("ocrText",""))
            lines=[s.strip() for s in raw.splitlines() if s.strip()]
            source={"image":report["source"],"panel":panel["file"]}
            for i,line in enumerate(lines):
                m=re.fullmatch(r"([\d.]+)\s*(mm|cm|m)",line,re.I)
                if m and i and re.search(r"[一-龯ぁ-んァ-ンA-Za-z]",lines[i-1]):
                    label=re.sub(r"\s*\([^)]*\)\s*$","",lines[i-1]).strip()
                    value=float(m[1])
                    dimensions.append(dict(source,label=label,meters=value*{"mm":.001,"cm":.01,"m":1}[m[2].lower()]))
                for p in re.finditer(r"([一-龯ぁ-んァ-ン]+)\s*[x×]\s*(\d+)",line,re.I):
                    parts.append(dict(source,label=p[1],quantity=int(p[2])))
                if re.search(r"材質|仕上げ|加工|彫刻|角丸|material|finish",line,re.I):
                    notes.append(dict(source,text=line))
    groups={}
    for d in dimensions:
        groups.setdefault(d["label"],set()).add(round(d["meters"],6))
    conflicts=[{"label":k,"valuesMeters":sorted(v)} for k,v in groups.items() if len(v)>1]
    return {"dimensions":dimensions,"parts":parts,"materialAndProcessNotes":notes,"conflicts":conflicts,"reviewRequired":True,"registrationReady":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("output")
    a=p.parse_args()
    result=extract(a.root)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
