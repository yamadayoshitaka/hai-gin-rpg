import json,sys,math
from pathlib import Path
from statistics import median

REGIONS={"head":(.02,.12),"upperTorso":(.18,.32),"waist":(.33,.43),"hips":(.44,.53),"upperLeg":(.55,.68),"lowerLeg":(.72,.91)}
def propose(comparison,limit=.08):
    if not 0<limit<=.1: raise ValueError("invalid limit")
    result={}
    for variant,record in comparison.items():
        regions={}
        for name,(lo,hi) in REGIONS.items():
            rows=[r for r in record.get("rows",[]) if lo<=r["heightFraction"]<=hi and all(math.isfinite(r[k]) and r[k]>0 for k in ("widthRatio","depthRatio"))]
            if len(rows)<3: continue
            w,d=(median(r[k] for r in rows) for k in ("widthRatio","depthRatio"))
            regions[name]=dict(sampleCount=len(rows),rawWidthRatio=w,rawDepthRatio=d,widthScale=max(1-limit,min(1+limit,w)),depthScale=max(1-limit,min(1+limit,d)),reviewed=False)
        result[variant]=dict(regions=regions,approved=False,applyToAnatomy=False,regionBandsProvisional=True)
    return result
if __name__=="__main__":
    src,out=map(Path,sys.argv[1:])
    result=propose(json.loads(src.read_text()))
    out.write_text(json.dumps(result,indent=2))
    print("Regional proposals:",{k:len(v["regions"]) for k,v in result.items()})
