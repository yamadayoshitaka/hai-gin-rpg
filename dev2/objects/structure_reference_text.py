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
            source={"image":report["source"],"panel":panel["file"],"objectScope":str(Path(report["source"]).parent)}
            table_unit=None
            for i,line in enumerate(lines):
                unit_match=re.search(r"(?:単位\s*[:：]?\s*|寸法\s*\()(mm|cm|m)\b",line,re.I)
                if unit_match:
                    table_unit=unit_match[1].lower()
                if table_unit and i and re.fullmatch(r"\d+(?:\.\d+)?",line) and re.search(r"[一-龯ぁ-んァ-ンA-Za-z]",lines[i-1]):
                    label=re.sub(r"\s*\([^)]*\)\s*$","",lines[i-1]).strip()
                    dimensions.append(dict(source,label=label,meters=float(line)*{"mm":.001,"cm":.01,"m":1}[table_unit],evidence="inherited_unit"))
                m=re.fullmatch(r"(\d+(?:\.\d+)?)\s*(mm|cm|m)",line,re.I)
                if m and i and re.search(r"[一-龯ぁ-んァ-ンA-Za-z]",lines[i-1]):
                    label=re.sub(r"\s*\([^)]*\)\s*$","",lines[i-1]).strip()
                    value=float(m[1])
                    dimensions.append(dict(source,label=label,meters=value*{"mm":.001,"cm":.01,"m":1}[m[2].lower()]))
                inline=re.fullmatch(r"([一-龯ぁ-んァ-ンーA-Za-z][一-龯ぁ-んァ-ンーA-Za-z _-]*?)\s*[:：=]?\s*(\d+(?:\.\d+)?)\s*(mm|cm|m)",line,re.I)
                if inline:
                    dimensions.append(dict(source,label=inline[1].strip(),meters=float(inline[2])*{"mm":.001,"cm":.01,"m":1}[inline[3].lower()],evidence="inline_unit"))
                for p in re.finditer(r"([一-龯ぁ-んァ-ンーA-Za-z][一-龯ぁ-んァ-ンーA-Za-z _-]*?)\s*[x×]\s*(\d+)(?![\d.])(?=\s*(?:$|[,、;；]|[個本枚点]))",line,re.I):
                    if int(p[2]) > 0:
                        parts.append(dict(source,label=p[1].strip(),quantity=int(p[2]),evidence="ocr_quantity"))
                if re.search(r"材質|仕上げ|加工|彫刻|角丸|material|finish",line,re.I):
                    notes.append(dict(source,text=line))
    # Preserve raw evidence; only group plausible dimension labels.
    aliases={"全高さ":"全高","全体高さ":"全高","全体幅":"全幅","全奥行":"奥行","奥行き":"奥行"}
    aliases.update({"height":"全高","overallheight":"全高","totalheight":"全高","width":"全幅","overallwidth":"全幅","totalwidth":"全幅","depth":"奥行","overalldepth":"奥行","length":"長さ","thickness":"厚さ","diameter":"直径","radius":"半径","seatheight":"座面高","seatwidth":"座面幅","seatdepth":"座面奥行","backrestheight":"背もたれ高","armrestheight":"肘掛け高"})
    uncertain=[]
    accepted=[]
    for d in dimensions:
        label=re.sub(r"\s+","",d["label"])
        label=re.sub(r"\s*[A-Z]\)$","",label)
        label=aliases.get(re.sub(r"[_-]", "", label).lower(),label)
        d["normalizedLabel"]=label
        if not re.fullmatch(r"[一-龯ぁ-んァ-ンー]+",label) or not re.search(r"高|幅|奥行|厚|長|径|太|半径|間隔|深",label):
            uncertain.append(d)
        else:
            accepted.append(d)
    groups={}
    for d in accepted:
        groups.setdefault((str(Path(d["image"]).parent),d["normalizedLabel"]),set()).add(round(d["meters"],6))
    conflicts=[{"objectScope":k[0],"label":k[1],"valuesMeters":sorted(v)} for k,v in groups.items() if len(v)>1]
    return {"dimensions":accepted,"uncertainDimensions":uncertain,"parts":parts,"materialAndProcessNotes":notes,"conflicts":conflicts,"reviewRequired":True,"registrationReady":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("output")
    a=p.parse_args()
    result=extract(a.root)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
