"""Resolve reviewed visual annotations and an optional grayscale height ROI into a candidate request."""
import argparse, hashlib, json, math
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
def resolve(q, root=ROOT):
    assert q["schemaVersion"]==1 and q["reviewRequired"] is True
    ref=q["reference"]
    manifest=json.loads((root/"asset-transfer.json").read_text())
    matches=[e for e in manifest["files"] if e["assetId"]==ref["assetId"] and e["role"]=="reference-primary"]
    assert len(matches)==1
    entry=matches[0]
    path=(root/entry["path"]).resolve()
    assert path.is_relative_to(root/"references")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==entry["sha256"]==ref["sha256"]
    ref["path"]=entry["path"]
    with Image.open(path) as im:
        im.load()
        ref["imageSizePx"]=list(im.size)
        if "heightSource" in q:
            h=q["heightSource"]
            x,y,r,b=h["roiPx"]
            assert 0<=x<r<=im.width and 0<=y<b<=im.height
            nx,ny=h["gridSize"]
            assert 2<=nx<=129 and 2<=ny<=129
            low,high=h["rangeM"]
            assert math.isfinite(low) and math.isfinite(high) and low<high
            pixels=list(im.crop((x,y,r,b)).convert("L").resize((nx,ny),Image.Resampling.BOX).getdata())
            lo,hi=min(pixels),max(pixels)
            assert hi>lo,"height ROI has no contrast"
            # Image rows increase down; world Y increases north.
            q["terrain"]["heightsM"]=[[round(low+(high-low)*(pixels[j*nx+i]-lo)/(hi-lo),4) for i in range(nx)] for j in reversed(range(ny))]
            q["terrain"]["cellSizeM"]=[h["sizeM"][0]/(nx-1),h["sizeM"][1]/(ny-1)]
    q["mode"]="structured_prototype"
    return q
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("request",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--root",type=Path,default=ROOT);a=p.parse_args()
    q=resolve(json.loads(a.request.read_text()),a.root)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(q,ensure_ascii=False,indent=2)+"\n")
