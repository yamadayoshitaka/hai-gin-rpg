"""Report missing evidence without auto-approving face identity."""
import json,sys,math
from pathlib import Path

def assess(views,refined):
    candidates=views["candidates"]
    rows=[]
    for item in refined:
        record=item["record"]
        score=item["evaluations"][-1]
        idx=record["candidateIndex"]
        c=candidates[idx]
        box=c["boxPx"]
        width=box[2]-box[0]
        rmse=score.get("heldOutRmsePx")
        rows.append(dict(candidateIndex=idx,viewHint=c.get("viewHint"),widthPx=width,rmsePx=rmse,normalizedRmse=rmse/width if rmse is not None and width>0 else None,identityReviewed=False))
    blockers=["identity and correspondence review required","independent validation required"]
    if not any(c.get("viewHint")=="side" for c in candidates): blockers.append("calibrated side reference missing")
    return dict(candidates=rows,blockers=blockers,ready=False,approved=False)

if __name__=="__main__":
    a,b,out=map(Path,sys.argv[1:])
    result=assess(json.loads(a.read_text()),json.loads(b.read_text()))
    out.write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
