"""P396: local Real-ESRGAN x4 restoration and prompted SAM2.1 segmentation.
AI is run on CPU; no inference API. All outputs are review-only.
The source remains authoritative for visible coverage and measured dimensions.
"""
from pathlib import Path
import json, time, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as ndi
import torch
from spandrel import ModelLoader, ImageModelDescriptor
from transformers import Sam2Model, Sam2Processor

ROOT=Path("work/p389/input/hair_only")
OUT=Path("work/p396_ai");OUT.mkdir(parents=True,exist_ok=True)
# Semantic prompts, NOT rectangular masks. Part attribution remains uncertain
# wherever multiple locks are connected or occluded.
PROMPTS={
 "front":{"fringe":(.14,0,.86,.65),"sideburn_left":(0,.25,.36,1),"sideburn_right":(.64,.25,1,1)},
 "left90":{"side_lock_left":(.50,.25,1,1),"braid_left":(.12,.05,.95,.45)},
 "right90":{"side_lock_right":(0,.25,.50,1),"braid_right":(.05,.05,.88,.45)},
 "back":{"rear_hair":(.02,.38,.98,1)},
 "left45":{"fringe_check":(0,0,.62,.72),"rear_check":(.48,.30,1,1)},
 "right45":{"fringe_check":(.38,0,1,.72),"rear_check":(0,.30,.52,1)}
}
def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    ck=Path("work/p396_weights/RealESRGAN_x4plus.pth")
    assert ck.stat().st_size>1000000
    sr=ModelLoader().load_from_file(str(ck));assert isinstance(sr,ImageModelDescriptor)
    sr.eval()
    ident="facebook/sam2.1-hiera-tiny"
    processor=Sam2Processor.from_pretrained(ident,revision="da4f09582a0488fcc80d5ec7c828062f6abc0d52")
    model=Sam2Model.from_pretrained(ident,revision="da4f09582a0488fcc80d5ec7c828062f6abc0d52").eval()
    report={"status":"running","ai_api_calls":0,"sr_model":"RealESRGAN_x4plus","sr_sha256":hashlib.sha256(ck.read_bytes()).hexdigest(),"sam_model":ident,"views":{},"review_only":True,"native_detail_recovered":False}
    def save(): (OUT/"ai_audit.json").write_text(json.dumps(report,indent=2))
    save();review=[];start=time.monotonic()
    for n,prompts in PROMPTS.items():
        t0=time.monotonic();im=Image.open(ROOT/(n+".png")).convert("RGBA");src=np.asarray(im)
        m=src[:,:,3]>127;h,w=m.shape;ys,xs=np.where(m);assert len(xs)>50
        x0,x1,y0,y1=map(int,(xs.min(),xs.max()+1,ys.min(),ys.max()+1))
        # Neutral background avoids magenta bleeding into SR predictions.
        rgb=src[:,:,:3].copy();rgb[~m]=[32,35,40]
        x=torch.from_numpy(rgb.copy()).permute(2,0,1)[None].float()/255
        with torch.inference_mode(): z=sr(x).clamp(0,1)
        arr=(z[0].permute(1,2,0).cpu().numpy()*255+.5).astype(np.uint8)
        enhanced=Image.fromarray(arr);W,H=enhanced.size
        assert (W,H)==(w*4,h*4),(n,W,H)
        enhanced.save(OUT/(n+"_ai4x.png"))
        scale=4096/max(W,H);dims=(round(W*scale),round(H*scale))
        enhanced.resize(dims,Image.Resampling.LANCZOS).save(OUT/(n+"_4k.jpg"),quality=95)
        boxes=[];seeds=[];labels=list(prompts)
        for label in labels:
            l,t,r,b=prompts[label]
            box=[(x0+(x1-x0)*l)*4,(y0+(y1-y0)*t)*4,(x0+(x1-x0)*r)*4,(y0+(y1-y0)*b)*4]
            boxes.append([float(q) for q in box])
            seed=np.zeros((H,W),bool);a,c,d,e=[int(round(q)) for q in box];seed[max(0,c):min(H,e),max(0,a):min(W,d)]=True;seeds.append(seed)
        inputs=processor(images=enhanced,input_boxes=[boxes],return_tensors="pt")
        with torch.inference_mode(): outputs=model(**inputs,multimask_output=True)
        raw=processor.post_process_masks(outputs.pred_masks.cpu(),inputs["original_sizes"])[0].numpy()
        conf=outputs.iou_scores.detach().cpu().numpy()[0]
        print(n,"SAM2 output",raw.shape,conf.shape,flush=True)
        assert raw.ndim==4 and raw.shape[0]==len(labels),(n,raw.shape)
        alpha=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize((W,H),Image.Resampling.LANCZOS))>127
        allowed=ndi.binary_dilation(alpha,iterations=5)
        overlay=np.asarray(enhanced).copy();records={}
        for i,label in enumerate(labels):
            candidates=[]
            for k,pm in enumerate(raw[i]):
                pm=(pm>0)&allowed
                if pm.sum()<40:continue
                seed=seeds[i]&alpha
                inside=float((pm&seed).sum()/pm.sum());coverage=float((pm&seed).sum()/max(1,seed.sum()))
                score=.45*float(conf[i,k])+.35*inside+.20*coverage
                candidates.append((score,k,inside,coverage,pm))
            assert candidates,(n,label,"SAM2 produced no usable mask")
            score,k,inside,coverage,pm=max(candidates,key=lambda q:q[0])
            # Reject gross misidentification; no quiet rectangle fallback.
            assert inside>=.35 and coverage>=.08,(n,label,inside,coverage)
            mask=Image.fromarray(pm.astype(np.uint8)*255)
            mask.save(OUT/(n+"_"+label+"_mask4x.png"))
            mask.resize(dims,Image.Resampling.NEAREST).save(OUT/(n+"_"+label+"_mask4k.png"))
            yy,xx=np.where(pm)
            records[label]={"mask4x":n+"_"+label+"_mask4x.png","sam_iou_prediction":float(conf[i,k]),"prompt_support":inside,"seed_coverage":coverage,"bbox4x":[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],"pixel_count":int(pm.sum()),"prompt_box4x":boxes[i]}
            col=np.array([(71,210,160),(255,151,65),(100,150,255)][i%3]);overlay[pm]=(.6*overlay[pm]+.4*col).astype(np.uint8)
        report["views"][n]={"native":[w,h],"ai4x":[W,H],"working4k":list(dims),"components":records,"seconds":round(time.monotonic()-t0,2)}
        review.append((n,Image.fromarray(overlay)));save()
    canvas=Image.new("RGB",(3*480,2*540),(32,35,40));draw=ImageDraw.Draw(canvas)
    for i,(n,im) in enumerate(review):
        im.thumbnail((470,510));x=i%3*480;y=i//3*540;canvas.paste(im,(x+(480-im.width)//2,y));draw.text((x+10,y+516),n,fill="white")
    canvas.save(OUT/"ai_parts_review.jpg",quality=94)
    report.update(status="inference_complete",seconds=round(time.monotonic()-start,2));save()
if __name__=="__main__":main()
