"""Combine four-view silhouette measurements without inventing absolute scale."""
import argparse,json,math
from pathlib import Path
def combine(data,height_m=None):
    if height_m is not None and (not math.isfinite(height_m) or height_m<=0): raise ValueError("invalid height")
    views=data["views"]
    ratios={}
    for name in ("front","right","back","left"):
        v=views[name]
        w,h=v["width_px"],v["height_px"]
        if not all(math.isfinite(x) and x>0 for x in (w,h)): raise ValueError("invalid bounds")
        ratios[name]=w/h
    width=(ratios["front"]+ratios["back"])/2
    depth=(ratios["right"]+ratios["left"])/2
    disagreement={"width":abs(ratios["front"]-ratios["back"])/width,"depth":abs(ratios["right"]-ratios["left"])/depth}
    return {"status":"candidate","coordinate":"Z-up","normalized_dimensions":{"width":width,"depth":depth,"height":1},"dimensions_m":None if height_m is None else {"width":width*height_m,"depth":depth*height_m,"height":height_m},"view_ratios":ratios,"opposite_view_disagreement":disagreement,"review_required":True,"warnings":["Assumes orthographic views with consistent pose and complete silhouettes.","Absolute dimensions require supplied height.","Part dimensions and anchors are not inferred by this stage."]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("measurements",type=Path);p.add_argument("output",type=Path);p.add_argument("--height-m",type=float);a=p.parse_args()
    a.output.write_text(json.dumps(combine(json.loads(a.measurements.read_text()),a.height_m),indent=2),encoding="utf-8")
