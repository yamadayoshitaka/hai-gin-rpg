"""Compare aligned binary hair masks; no implicit resize or alignment."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
VIEWS=("front","back","left","right","top","bottom","front_left","front_right","back_left","back_right")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("reference",type=Path)
    p.add_argument("render",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    scores={}
    for view in VIEWS:
        ref=np.asarray(Image.open(a.reference/(view+".png")).convert("L"))>127
        actual=np.asarray(Image.open(a.render/(view+".png")).convert("L"))>127
        if ref.shape!=actual.shape or min(ref.shape)<4096:
            raise ValueError(f"{view}: aligned 4K masks required")
        union=np.count_nonzero(ref|actual)
        if not union or not ref.any(): raise ValueError(f"{view}: empty reference")
        missing=ref&~actual
        excess=actual&~ref
        iou=float(np.count_nonzero(ref&actual)/union)
        diff=np.zeros((*ref.shape,3),dtype=np.uint8)
        diff[ref&actual]=(110,110,110)
        diff[missing]=(255,60,60)
        diff[excess]=(60,130,255)
        Image.fromarray(diff).save(a.out/(view+"_diff.png"))
        scores[view]={"iou":iou,"missing_pixels":int(missing.sum()),"excess_pixels":int(excess.sum())}
    report={"views":scores,"minimum_iou":min(s["iou"] for s in scores.values()),"silhouette_gate_pass":all(s["iou"]>=.95 for s in scores.values()),"geometry_modified":False}
    (a.out/"p586_comparison.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__": main()
