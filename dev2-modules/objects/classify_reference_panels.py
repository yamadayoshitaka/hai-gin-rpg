"""Conservative OCR classification; ambiguous panels remain unassigned."""
import argparse
import json
import re
import subprocess
from pathlib import Path

LABELS={"front":"front","rear":"back","back":"back","right":"right","left":"left","top":"top","bottom":"bottom","detail":"detail","perspective":"perspective"}

def classify(folder):
    folder=Path(folder)
    report=json.loads((folder/"panels.json").read_text())
    for panel in report["panels"]:
        p=folder/panel["file"]
        result=subprocess.run(["tesseract",str(p),"stdout","--psm","11"],capture_output=True,text=True,check=True)
        words=set(re.findall(r"[a-z]+",result.stdout.lower()))
        hits=sorted({LABELS[w] for w in words if w in LABELS})
        panel["ocrText"]=result.stdout.strip()
        panel["viewCandidates"]=hits
        panel["view"]=hits[0] if len(hits)==1 else None
        panel["reviewRequired"]=True
    report["reviewRequired"]=True
    (folder/"classified-panels.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder")
    a=p.parse_args()
    print(json.dumps(classify(a.folder),indent=2))
