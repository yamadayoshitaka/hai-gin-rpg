"""Normalize crop landmarks into original image pixels; retain review requirement."""
import json
import math
import argparse
from pathlib import Path

def select(report):
    candidates = []
    for item in report["results"]:
        x0,y0,x1,y1 = item["cropPx"]
        points = {k:[x0+p[0]*(x1-x0),y0+p[1]*(y1-y0)] for k,p in item["landmarks"].items()}
        if len(points)<468 or not all(math.isfinite(v) for p in points.values() for v in p):
            continue
        xs,ys = zip(*points.values())
        box = [min(xs),min(ys),max(xs),max(ys)]
        area = (box[2]-box[0])*(box[3]-box[1])
        if area<=0:
            continue
        candidates.append({"boxPx":box,"landmarksPx":points,"cropPx":item["cropPx"],"modelSha256":item["modelSha256"],"view":"unassigned"})
    def iou(a,b):
        inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
        union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
        return inter/union if union else 0
    kept=[]
    for c in candidates:
        if not any(iou(c["boxPx"],k["boxPx"])>.5 for k in kept):
            kept.append(c)
    return {"candidates":kept,"reviewRequired":True,"metricCalibrationRequired":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report")
    p.add_argument("output")
    a=p.parse_args()
    result=select(json.loads(Path(a.report).read_text()))
    if not result["candidates"]:
        raise ValueError("no usable face candidates")
    Path(a.output).write_text(json.dumps(result,indent=2))
