"""Conservative view hints; never authorize metric fitting automatically."""
import json
import argparse
import math
from pathlib import Path

def classify(candidate):
    p=candidate["landmarksPx"]
    a,b,n=(p[str(i)] for i in (33,263,1))
    d=math.dist(a,b)
    if d<1:
        return {"viewHint":"unknown","reviewRequired":True}
    axis=[(b[i]-a[i])/d for i in range(2)]
    offset=sum((n[i]-(a[i]+b[i])/2)*axis[i] for i in range(2))/d
    hint="front-candidate" if abs(offset)<.12 else "oblique-candidate" if abs(offset)<.35 else "side-candidate"
    return {"viewHint":hint,"noseOffsetRatio":offset,"reviewRequired":True,"metricCalibrationRequired":True}

def run(report):
    return {"candidates":[dict(c,**classify(c)) for c in report["candidates"]],"reviewRequired":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("output")
    a=p.parse_args()
    Path(a.output).write_text(json.dumps(run(json.loads(Path(a.input).read_text())),indent=2))
