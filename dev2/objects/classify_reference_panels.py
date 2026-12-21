"""Conservative OCR classification; ambiguous panels remain unassigned."""
import argparse
import csv
import io
from PIL import Image
import numpy as np
import json
import re
import subprocess
from pathlib import Path

LABELS={"front":"front","rear":"back","back":"back","right":"right","left":"left","top":"top","bottom":"bottom","detail":"detail","perspective":"perspective"}

JP_LABELS={"正面":"front","背面":"back","後面":"back","右側面":"right","左側面":"left","上面":"top","下面":"bottom","詳細":"detail","斜視":"perspective"}

def classify(folder):
    folder=Path(folder)
    report=json.loads((folder/"panels.json").read_text())
    sheet=subprocess.run(["tesseract",report["source"],"stdout","-l","jpn+eng","--psm","11","tsv"],capture_output=True,text=True,check=True)
    tokens=[]
    for row in csv.DictReader(io.StringIO(sheet.stdout),delimiter="\t"):
        if row.get("text","").strip():
            tokens.append({"text":row["text"],"x":int(row["left"]),"y":int(row["top"]),"w":int(row["width"]),"h":int(row["height"])})
    report["sheetTextTokens"]=tokens
    for panel in report["panels"]:
        x0,y0,x1,y1=panel["bbox"]
        margin=max(8,int((y1-y0)*.12))
        nearby=[t for t in tokens if x0<=t["x"]+t["w"]/2<=x1 and y0-margin<=t["y"]+t["h"]/2<=y1]
        panel["spatialTextCandidates"]=nearby
        p=folder/panel["file"]
        result=subprocess.run(["tesseract",str(p),"stdout","-l","jpn+eng","--psm","11"],capture_output=True,text=True,check=True)
        words=set(re.findall(r"[a-z]+",result.stdout.lower()))
        hits=sorted({LABELS[w] for w in words if w in LABELS} | {v for k,v in JP_LABELS.items() if k in result.stdout.replace(" ","")})
        panel["ocrText"]=result.stdout.strip()
        panel["dimensionCandidates"]=[{"value":float(m.group(1)),"unit":m.group(2).lower()} for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(mm|cm|m)\b",result.stdout,re.I)]
        compact=re.sub(r"\s+","",result.stdout)
        roles=[]
        if re.search(r"主要寸法|寸法一覧|dimensiontable",compact,re.I): roles.append("dimension_table")
        if re.search(r"部品構成|partslist",compact,re.I): roles.append("parts_list")
        if re.search(r"仕様メモ|specification",compact,re.I): roles.append("specification")
        panel["documentRoles"]=roles
        heading=" ".join(t["text"] for t in sorted(nearby,key=lambda t:(t["y"]//10,t["x"])) if t["y"]+t["h"]/2<y0)
        heading_words=set(re.findall(r"[a-z]+",heading.lower()))
        heading_hits=sorted({LABELS[w] for w in heading_words if w in LABELS} | {v for k,v in JP_LABELS.items() if k in heading.replace(" ","")})
        panel["headingViewCandidates"]=heading_hits
        hits=sorted(set(hits)|set(heading_hits))
        panel["viewCandidates"]=hits
        panel["view"]=hits[0] if len(hits)==1 and not roles else None
        a=np.asarray(Image.open(p).convert("RGB"),dtype=np.int16)
        border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
        mask=np.max(np.abs(a-np.median(border,axis=0)),axis=2)>35
        yy,xx=np.where(mask)
        if len(xx):
            w=int(xx.max()-xx.min()+1)
            h=int(yy.max()-yy.min()+1)
            panel["shapeEvidence"]={"bboxWidth":w,"bboxHeight":h,"aspectRatio":w/h,"foregroundFraction":float(mask.mean()),"horizontalSymmetry":float(np.mean(mask==mask[:,::-1]))}
        panel["reviewRequired"]=True
    anchors=[p for p in report["panels"] if p.get("view") in ("front","back") and p.get("shapeEvidence")]
    for panel in report["panels"]:
        if panel.get("view") or panel.get("documentRoles") or not panel.get("shapeEvidence") or not anchors:
            continue
        shape=panel["shapeEvidence"]
        ratio=shape["aspectRatio"]
        distances=[abs(ratio-a["shapeEvidence"]["aspectRatio"]) for a in anchors]
        panel["shapeViewCandidates"]=["left","right"] if min(distances)>.12 else ["front","back","left","right"]
        panel["shapeViewReason"]="aspect ratio comparison only; orientation not confirmed"
    report["reviewRequired"]=True
    (folder/"classified-panels.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder")
    a=p.parse_args()
    print(json.dumps(classify(a.folder),indent=2))
