"""Compare already aligned reference and rendered masks; never silently rescale."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
VIEWS=("front","right","back","left")
def compare(reference,rendered,output):
    output.mkdir(parents=True,exist_ok=True)
    results={}
    for v in VIEWS:
        with Image.open(reference/(v+"_mask.png")) as a, Image.open(rendered/(v+"_mask.png")) as b:
            r=np.asarray(a.convert("L"))>=128
            p=np.asarray(b.convert("L"))>=128
        if r.shape!=p.shape: raise ValueError("unaligned image dimensions: "+v)
        union=int((r|p).sum())
        if not union or not r.any(): raise ValueError("empty reference: "+v)
        intersection=int((r&p).sum())
        rgb=np.zeros((*r.shape,3),dtype=np.uint8)
        rgb[r&p]=[190,190,190];rgb[r&~p]=[255,70,70];rgb[p&~r]=[70,140,255]
        Image.fromarray(rgb).save(output/(v+"_error.png"))
        results[v]={"iou":intersection/union,"missing_pixels":int((r&~p).sum()),"extra_pixels":int((p&~r).sum())}
    report={"views":results,"mean_iou":sum(x["iou"] for x in results.values())/4,"silhouette_gate":all(x["iou"]>=.95 for x in results.values()),"alignment_verified":False,"semantic_quality_verified":False,"auto_approve":False}
    (output/"comparison.json").write_text(json.dumps(report,indent=2))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("reference","rendered","output"):p.add_argument(name,type=Path)
    a=p.parse_args();compare(a.reference,a.rendered,a.output)
