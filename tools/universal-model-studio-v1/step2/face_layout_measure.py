"""Measure frontal layout in iris-normalized image coordinates; no depth inference."""
import argparse,json,math
from pathlib import Path
def measure(report):
    if report.get("view")!="front" or not report.get("fit_ready"):
        raise ValueError("eligible frontal report required")
    p=report["landmarks_native_px"]
    if len(p)!=478 or not all(len(v)==2 and all(math.isfinite(x) for x in v) for v in p):
        raise ValueError("invalid points")
    a,b=p[468],p[473]
    scale=math.dist(a,b)
    if scale<5: raise ValueError("invalid iris baseline")
    origin=[(a[i]+b[i])/2 for i in range(2)]
    ux,uy=(b[0]-a[0])/scale,(b[1]-a[1])/scale
    if ux<0: ux,uy=-ux,-uy
    def xy(i):
        x,y=[p[i][j]-origin[j] for j in range(2)]
        return [(x*ux+y*uy)/scale,(-x*uy+y*ux)/scale]
    groups={"jaw":[172,136,150,149,176,148,152,377,400,378,379,365,397],
            "nose":[168,6,197,195,5,4,1,98,327],
            "mouth":[61,291,0,17],"brows":[70,63,105,66,107,336,296,334,293,300],
            "face_outline":[10,234,454,152]}
    return {"source_sha256":report["sha256"],"unit":"iris_spacing_ratio",
            "groups":{k:{str(i):xy(i) for i in ids} for k,ids in groups.items()},
            "depth_verified":False,"geometry_fit_verified":False,"auto_approve":False}
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path);parser.add_argument("output",type=Path)
    a=parser.parse_args()
    a.output.write_text(json.dumps(measure(json.loads(a.report.read_text())),indent=2))
