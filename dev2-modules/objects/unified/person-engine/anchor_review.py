"""Prepare unapproved anchor records for a selected reference face."""
import json
import argparse
from pathlib import Path

def prepare(report,semantics,index):
    candidate=report["candidates"][index]
    records=[]
    for region,ids in semantics["regions"].items():
        ids=sum(ids.values(),[]) if isinstance(ids,dict) else ids
        for i in ids:
            pixel=candidate["landmarksPx"].get(str(i))
            if pixel is not None:
                records.append({"region":region,"landmark":i,"pixel":pixel,"sourceVertex":None,"reviewed":False})
    return {"candidateIndex":index,"boxPx":candidate["boxPx"],"modelSha256":candidate.get("modelSha256"),"identityReviewed":False,"anchors":records}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("views")
    p.add_argument("semantics")
    p.add_argument("output")
    p.add_argument("--candidate",type=int,required=True)
    a=p.parse_args()
    if a.candidate<0: p.error("negative candidate")
    Path(a.output).write_text(json.dumps(prepare(json.loads(Path(a.views).read_text()),json.loads(Path(a.semantics).read_text()),a.candidate),indent=2))
