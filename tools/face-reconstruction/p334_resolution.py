"""4K source restoration, called only from the actual Blender master.
Native pixels remain the independent evaluation reference; no invented observed details."""
from pathlib import Path
import bpy, json, hashlib
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageOps

def enhance(src,size):
    # Conservative native-domain denoise and edge recovery; bounded luminance only.
    src=src.convert("RGB")
    raw=np.asarray(src,dtype=np.float32)
    med=np.asarray(src.filter(ImageFilter.MedianFilter(3)),dtype=np.float32)
    # Smooth low-amplitude speckle, not strong contours or color boundaries.
    diff=med-raw
    den=raw+np.where(abs(diff)<=8,.35*diff,0)
    den=Image.fromarray(np.uint8(np.clip(den,0,255)))
    up=den.resize(size,Image.Resampling.LANCZOS)
    # Avoid oversharpening at large upscale ratios: clamp luma correction.
    y,cb,cr=up.convert("YCbCr").split()
    a=np.asarray(y,dtype=np.float32)
    smooth=np.asarray(y.filter(ImageFilter.GaussianBlur(1.4)),dtype=np.float32)
    detail=np.clip(.55*(a-smooth),-4,4)
    return Image.merge("YCbCr",(Image.fromarray(np.uint8(np.clip(a+detail,0,255))),cb,cr)).convert("RGB")

def prepare(o):
    if not bpy.app.background: raise RuntimeError("4K intake must run in Blender batch")
    out=o/"highres";out.mkdir(exist_ok=True)
    records={}
    review=Image.new("RGB",(1200,((34+3)//4)*300),(35,35,38));draw=ImageDraw.Draw(review)
    for i,p in enumerate(sorted((o/"native").glob("*.png"))):
        with Image.open(p) as src:
            src=src.convert("RGB")
            scale=4096/max(src.size)
            size=tuple(round(x*scale) for x in src.size)
            dest=out/p.name
            fixed=enhance(src,size);fixed.save(dest,compress_level=3)
            # Downsample back to native and verify correction did not change identity/structure grossly.
            back=np.asarray(fixed.resize(src.size,Image.Resampling.LANCZOS),dtype=np.float32)
            mae=float(np.mean(abs(back-np.asarray(src,dtype=np.float32))))
            if mae>8: raise ValueError("4K restoration changed source excessively: "+p.name)
            records[p.stem]={"native":list(src.size),"output":list(size),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"working_sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"native_roundtrip_rgb_mae":mae}
            x=(i%4)*300;y=(i//4)*300
            for k,img in enumerate((src,fixed)):
                q=ImageOps.contain(img,(144,260));review.paste(q,(x+k*150+(150-q.width)//2,y+(260-q.height)//2))
            draw.text((x+4,y+265),p.stem,fill="white")
    if len(records)!=34:raise ValueError("expected 34 source crops")
    review.save(o/"high_resolution_review.jpg",quality=94)
    result={"count":len(records),"min_output_side":min(min(x["output"]) for x in records.values()),"min_long_side":min(max(x["output"]) for x in records.values()),"native_detail_added":False,"working_images_only":True,"blender_version":bpy.app.version_string,"method":"bounded native speckle reduction, Lanczos, clamped luminance recovery; original geometry and audit unchanged","cells":records}
    (o/"high_resolution.json").write_text(json.dumps(result,indent=2))
    return result
