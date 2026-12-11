"""P506: measure exact alpha row extremes at 2561 heights, no band pooling."""
import json,os
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path("work/p506");I=R/"intake/corrected";O=R/"measure";O.mkdir(parents=True,exist_ok=True)
m=json.loads((I/"candidate_manifest.json").read_text())
names=["front","back","left_profile","right_profile","left_45","right_45","top","bottom"]
data={}
for name in names:
    key="bald/"+name;p=I/m["slots"][key]["path"]
    im=Image.open(p).convert("RGBA");w,h=im.size
    ai_root=os.environ.get("P529_4K_ROOT")
    if ai_root:
        ai=Path(ai_root)/key/"working_rgba.png"
        assert ai.is_file(),f"missing FSRCNN working image: {key}"
        im=Image.open(ai).convert("RGBA")
        assert max(im.size)==4096,"working image is not 4K"
        assert abs(im.width/im.height-w/h)<.005,"working image aspect mismatch"
    else:
        sc=4096/max(w,h);im=im.resize((round(w*sc),round(h*sc)),Image.Resampling.BICUBIC)
    a=np.asarray(im);mask=a[:,:,3]>=128
    ys,xs=np.where(mask);x0,y0,x1,y1=map(int,(xs.min(),ys.min(),xs.max(),ys.max()))
    ys=np.rint(np.linspace(y0,y1,2561)).astype(int)
    rows=[]
    for y in ys:
        xx=np.flatnonzero(mask[y]);rows.append([float(xx[0]),float(xx[-1])] if len(xx) else [None,None])
    v=np.asarray([[np.nan if x is None else x for x in row] for row in rows])
    z=np.linspace(0,1,2561)
    for k in range(2):
        ok=np.isfinite(v[:,k]);assert ok.sum()>200
        v[:,k]=np.interp(z,z[ok],v[ok,k])
    center=(x0+x1)/2;H=y1-y0
    data[name]={"size":list(im.size),"bbox":[x0,y0,x1,y1],"native_size":[w,h],"xy":v.tolist(),"signed":((v-center)/H).tolist()}
    im.save(O/(name+".png"),compress_level=1)
    print("P506_MEASURE",name,2561,"native",w,h,"working",im.size,flush=True)
(O/"measurements.json").write_text(json.dumps(data))
# Reference crops, not registered landmark measurements.
for key in ["assy/hairline_attach","assy/ear_nape_attach","bald/eyes_open","bald/ear_left","bald/ear_right","hair/roots"]:
    im=Image.open(I/m["slots"][key]["path"]).convert("RGBA")
    im.thumbnail((800,800));im.save(O/(key.replace("/","_")+".png"))
