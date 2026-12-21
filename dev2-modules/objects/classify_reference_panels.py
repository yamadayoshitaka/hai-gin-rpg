"""Conservative OCR classification; ambiguous panels remain unassigned."""
import argparse
import csv
import io
from PIL import Image, ImageOps
import numpy as np
import json
import re
import subprocess
from pathlib import Path

LABELS={"front":"front","rear":"back","back":"back","right":"right","left":"left","top":"top","bottom":"bottom","detail":"detail","perspective":"perspective"}

JP_LABELS={"正面":"front","背面":"back","後面":"back","右側面":"right","左側面":"left","上面":"top","下面":"bottom","詳細":"detail","斜視":"perspective"}

def label_hits(text):
    words=set(re.findall(r"[a-z]+",text.lower()))
    return {LABELS[w] for w in words if w in LABELS} | {v for k,v in JP_LABELS.items() if k in re.sub(r"\s+","",text)}

_paddle=None
def paddle_heading(path):
    global _paddle
    try:
        from paddleocr import PaddleOCR
        if _paddle is None:
            _paddle=PaddleOCR(use_angle_cls=False,lang="japan",use_gpu=False,show_log=False)
        result=_paddle.ocr(str(path),cls=False)
        return [line[1][0] for page in (result or []) if page for line in page if line[1][1]>=0.65]
    except ImportError:
        return []

def heading_ocr(sheet, bbox, folder):
    x0,y0,x1,y1=bbox
    margin=max(32,int((y1-y0)*.45))
    crop=sheet.crop((x0,max(0,y0-margin),x1,min(sheet.height,y0+margin//2)))
    gray=ImageOps.autocontrast(crop.convert("L"))
    gray=gray.resize((gray.width*3,gray.height*3),Image.Resampling.LANCZOS)
    path=folder/"heading-ocr.png"
    texts=[]
    for variant in (gray,gray.point(lambda v: 255 if v>150 else 0)):
        variant.save(path)
        for mode in ("6","7","11"):
            result=subprocess.run(["tesseract",str(path),"stdout","-l","jpn+eng","--psm",mode],capture_output=True,text=True,check=True)
            texts.append(result.stdout.strip())
    if not any(label_hits(t) for t in texts):
        gray.save(path)
        texts.extend(paddle_heading(path))
    return texts

def classify(folder):
    folder=Path(folder)
    report=json.loads((folder/"panels.json").read_text())
    sheet=subprocess.run(["tesseract",report["source"],"stdout","-l","jpn+eng","--psm","11","tsv"],capture_output=True,text=True,check=True)
    tokens=[]
    for row in csv.DictReader(io.StringIO(sheet.stdout),delimiter="\t"):
        if row.get("text","").strip():
            tokens.append({"text":row["text"],"x":int(row["left"]),"y":int(row["top"]),"w":int(row["width"]),"h":int(row["height"])})
    report["sheetTextTokens"]=tokens
    original=Image.open(report["source"]).convert("RGB")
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
        extra=heading_ocr(original,panel["bbox"],folder) if not roles and not hits and not heading_hits else []
        panel["enhancedHeadingOCR"]=extra
        hits=sorted(set(hits)|set(heading_hits)|set().union(*(label_hits(t) for t in extra)))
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
