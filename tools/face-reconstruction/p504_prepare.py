"""P504: immutable P503 PNG candidates, 4K alpha/contours, review only."""
import json, hashlib
from pathlib import Path
import numpy as np, cv2
from PIL import Image,ImageOps,ImageDraw
from scipy import ndimage as ndi
root=Path("work/p503");out=Path("work/p504");out.mkdir(parents=True,exist_ok=True)
m=json.loads((root/"corrected/candidate_manifest.json").read_text())
assert len(m["slots"])==60
native=root/"native";corrected=root/"corrected"
summary={"schema":"p502-4k-contour-summary-v1","character":m["character"],"identity_sha256":m["identity_sha256"],"source_revision":"P503","review_only":True,"bald":{},"hair":{}}
records={}; dirs=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
bald=["front","back","left_profile","right_profile","left_45","right_45"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
canvas=Image.new("RGB",(1200,2200),(38,38,38));draw=ImageDraw.Draw(canvas)
cv2.setNumThreads(4)
for i,(key,r) in enumerate(sorted(m["slots"].items())):
    p=corrected/r["path"];assert sha(p)==r["sha256"]
    orig=native/r["path"];assert sha(orig)==r["original_png_sha256"]
    im=np.array(Image.open(p).convert("RGBA"));h,w=im.shape[:2]
    assert min(h,w)>=16
    mask=im[:,:,3]>=128
    assert mask.any(),key
    # 4K processing alpha, RGB from exact PNG. No invented native detail.
    scale=4096/max(w,h);size=(round(w*scale),round(h*scale))
    a=cv2.resize(im[:,:,3],size,interpolation=cv2.INTER_LINEAR)
    mm=a>=128
    yy,xx=np.where(mm); assert len(xx)>10,key
    x0,y0,x1,y1=map(int,(xx.min(),yy.min(),xx.max(),yy.max()))
    dest=out/"source"/key;dest.mkdir(parents=True,exist_ok=True)
    Image.fromarray(im).save(dest/"source.png")
    # Full resolution working PNG stored for internal measurement; no JPG input.
    rgb=cv2.resize(im[:,:,:3],size,interpolation=cv2.INTER_CUBIC)
    Image.fromarray(np.dstack((rgb,a))).save(dest/"working.png",compress_level=1)
    del rgb
    rows=[]
    for t in np.linspace(0,1,257):
        y=round(y0+t*(y1-y0));z=np.flatnonzero(mm[max(y0,y-3):min(y1+1,y+4)].any(0))
        if not len(z):z=np.array([x0,x1])
        rows.append([round((z[0]-(x0+x1)/2)/max(1,y1-y0)*1000),round((z[-1]-(x0+x1)/2)/max(1,y1-y0)*1000)])
    contours,hierarchy=cv2.findContours(mm.astype(np.uint8),cv2.RETR_TREE,cv2.CHAIN_APPROX_NONE)
    loops=[]
    for j,c in enumerate(contours):
        if len(c)<8:continue
        poly=cv2.approxPolyDP(c,1.5,True).reshape(-1,2)
        if len(poly)>=3:loops.append({"parent":int(hierarchy[0,j,3]),"index":j,"xy":poly.tolist()})
    (dest/"trace.json").write_text(json.dumps({"size":list(size),"loops":loops}))
    rec={"size":list(size),"bbox":[x0,y0,x1,y1],"widths_milli":rows,"sha":sha(p)}
    group,name=key.split("/")
    if group=="bald" and name in bald:summary["bald"][name]=rec
    if group=="hair" and name in dirs:summary["hair"][name]=rec
    colors=im[:,:,:3][mask];med=np.median(colors,axis=0).tolist()
    records[key]={**rec,"native_size":[w,h],"native_sha256":sha(orig),"rgb_median":med,"foreground_fraction":float(mask.mean()),"aspect":(x1-x0+1)/max(1,y1-y0+1),"semantic_approved":False}
    th=Image.fromarray(im);th.thumbnail((190,185));x=(i%6)*200;y=(i//6)*220
    canvas.paste(th,(x+(200-th.width)//2,y+5),th);draw.text((x+3,y+195),key,fill="white")
    print("P504_SOURCE",key,size,flush=True)
canvas.save(out/"native_60_review.jpg",quality=92)
(out/"contours.json").write_text(json.dumps(summary))
(out/"sources.json").write_text(json.dumps(records,indent=2))
assert len(summary["hair"])==10 and len(summary["bald"])==6
print("P504_INPUT_60_OK",flush=True)
