"""Non-destructive 4K input restoration. Original geometry is authoritative."""
from pathlib import Path
import ast,json,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageOps,ImageChops
from scipy import ndimage as ndi
import torch
OUT=Path("work/p398_input_restore")
def source_cells():
    p=Path("tools/face-reconstruction/p372_common_input.py")
    tree=ast.parse(p.read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="cells")
    ns={"NAMES":("front","left45","left90","back","right90","right45")}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(p),"exec"),ns)
    return ns["cells"]()
def restore_sheet(source,sheet,sr):
    OUT.mkdir(parents=True,exist_ok=True)
    source=Path(source);before=hashlib.sha256(source.read_bytes()).hexdigest()
    report={"source_sha256":before,"original_unchanged":False,"native_detail_recovered":False,"method":"Real-ESRGAN 4x; 4K resampling; bounded skin illumination and isolated dark outlier correction","cells":{},"passed":False}
    pics=[]
    def save(): (OUT/"input_restore_audit.json").write_text(json.dumps(report,indent=2))
    save()
    for name,box in source_cells().items():
        if not name.startswith(("bald_","expr_","viseme_")):continue
        b=tuple(round(q*(sheet.width/1536 if j%2==0 else sheet.height/1024)) for j,q in enumerate(box))
        raw=sheet.crop(b).convert("RGB");w,h=raw.size
        x=torch.from_numpy(np.asarray(raw).copy()).permute(2,0,1)[None].float()/255
        with torch.inference_mode():z=sr(x).clamp(0,1)
        a=(z[0].permute(1,2,0).cpu().numpy()*255+.5).astype(np.uint8)
        enhanced=Image.fromarray(a);W,H=enhanced.size
        scale=4096/max(W,H);size=(round(W*scale),round(H*scale))
        hi=enhanced.resize(size,Image.Resampling.LANCZOS);raw4=raw.resize(size,Image.Resampling.BICUBIC)
        rgb=a.astype(np.float32)/255.;lum=rgb@np.array([.2126,.7152,.0722],np.float32)
        skin=(rgb[:,:,0]-rgb[:,:,2]>.045)&(rgb[:,:,0]-rgb[:,:,1]>.012)&(lum>.24)&(lum<.96)
        skin&=(rgb[:,:,0]-rgb[:,:,1]<.19)&(rgb[:,:,1]-rgb[:,:,2]<.25)
        safe=ndi.binary_erosion(skin,iterations=max(2,round(H*.008)))
        sigma=max(3,H*.045)
        smooth=ndi.gaussian_filter(lum*safe,sigma)/np.maximum(ndi.gaussian_filter(safe.astype(np.float32),sigma),1e-4)
        med=float(np.median(lum[safe])) if safe.any() else .5
        gain=np.clip((med/np.maximum(smooth,.12))**.36,.88,1.14)
        local=ndi.median_filter(lum,size=5);residual=local-lum
        dark=safe&(residual>.035)&(residual<.15)
        labels,_=ndi.label(dark);counts=np.bincount(labels.ravel());counts[0]=0
        small=(labels>0)&(counts[labels]<=max(5,round(H*W*.000035)))
        correction=np.clip(np.where(safe,lum*(gain-1),0)+np.where(small,residual*.60,0),-.065,.065)
        anchor=np.asarray(raw.resize(enhanced.size,Image.Resampling.BICUBIC),dtype=np.float32)/255.
        drift=np.mean(abs(rgb-anchor),axis=2)
        blend=np.clip((.12-drift)/.08,0,1)*.55
        bm=Image.fromarray(np.uint8(blend*255)).resize(size,Image.Resampling.BILINEAR)
        geometry=Image.composite(hi,raw4,bm)
        # The correction field is applied to the actual 4K pixels. No warp.
        pos=Image.fromarray(np.uint8(np.maximum(correction,0)*255)).resize(size,Image.Resampling.BILINEAR)
        neg=Image.fromarray(np.uint8(np.maximum(-correction,0)*255)).resize(size,Image.Resampling.BILINEAR)
        high=ImageChops.add(geometry,Image.merge("RGB",(pos,pos,pos)))
        high=ImageChops.subtract(high,Image.merge("RGB",(neg,neg,neg)))
        err=float(np.mean(abs(np.asarray(high.resize(raw.size,Image.Resampling.LANCZOS),float)-np.asarray(raw,float))))
        accepted=bool(err<=12 and safe.sum()>=20)
        if not accepted:high=raw4;geometry=raw4
        # Only neutral skin is baked; expression images are geometry/review.
        high.save(OUT/(name+"_skin4k.jpg"),quality=95,subsampling=0)
        geometry.save(OUT/(name+"_geometry4k.jpg"),quality=95,subsampling=0)
        report["cells"][name]={"native":list(raw.size),"sr4x":list(enhanced.size),"actual_4k":list(high.size),"candidate_accepted":accepted,"native_rgb_mae":err,"isolated_dark_pixels_4x":int(small.sum()),"fallback_to_source":not accepted,"texture_role":"neutral_skin_only" if name.startswith("bald_") else "review_only_no_texture_bake"}
        thumbs=[ImageOps.contain(im,(294,280)) for im in (raw,hi,high)]
        pics.append((name,thumbs));save()
    assert len(report["cells"])==19,len(report["cells"])
    canvas=Image.new("RGB",(900,len(pics)*310),(34,36,40));draw=ImageDraw.Draw(canvas)
    for i,(name,thumbs) in enumerate(pics):
        for j,(im,label) in enumerate(zip(thumbs,("native","4K before","4K corrected"))):
            canvas.paste(im,(j*300+(300-im.width)//2,i*310));draw.text((j*300+6,i*310+283),name+" "+label,fill="white")
    canvas.save(OUT/"input_restore_review.jpg",quality=92)
    report["original_unchanged"]=hashlib.sha256(source.read_bytes()).hexdigest()==before
    report["passed"]=report["original_unchanged"] and all(max(v["actual_4k"])==4096 for v in report["cells"].values())
    save();assert report["passed"],"input restoration outputs incomplete"
