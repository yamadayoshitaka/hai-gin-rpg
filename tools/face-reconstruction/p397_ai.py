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

import os
ROOT=Path("work/p397_ai");OUT=ROOT;OUT.mkdir(parents=True,exist_ok=True)
# Source cells are the original 34-panel sheet's intact portraits, not hair-only references.
NAMES=("front","left45","left90","back","right90","right45")
EDGES=[378,567,761,958,1150,1346,1536]
# Prompt coordinates in the intact portrait crop, based on the source layout.
PROMPTS={
"front":{"crown":(.10,.015,.90,.40),"fringe_left":(.16,.06,.49,.55),"fringe_right":(.51,.06,.84,.55),"sideburn_left":(.12,.27,.39,.96),"sideburn_right":(.64,.25,.89,.95)},
"left45":{"crown":(.08,.01,.93,.44),"sideburn_left":(.08,.22,.44,.98),"braid":(.38,.04,.94,.48)},
"left90":{"crown":(.12,.01,.94,.43),"sideburn_left":(.15,.18,.48,.98),"braid":(.36,.04,.95,.49),"bun":(.62,.25,.96,.62),"ribbon":(.69,.47,.98,.85)},
"back":{"crown":(.13,.01,.87,.44),"bun":(.23,.24,.78,.65),"braid_left":(.12,.16,.52,.61),"braid_right":(.48,.16,.88,.61),"sideburn_left":(.12,.35,.39,.91),"sideburn_right":(.61,.35,.88,.91),"ribbon":(.31,.51,.69,.97)},
"right90":{"crown":(.07,.01,.90,.45),"sideburn_right":(.53,.18,.88,.98),"braid":(.06,.04,.65,.49),"bun":(.04,.25,.38,.63),"ribbon":(.03,.47,.32,.85)},
"right45":{"crown":(.08,.01,.93,.44),"sideburn_check":(.08,.22,.44,.98),"braid":(.38,.04,.94,.48)}
}
def main():
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    ck=Path("work/p396_weights/RealESRGAN_x4plus.pth")
    sr=ModelLoader().load_from_file(str(ck));assert isinstance(sr,ImageModelDescriptor);sr.eval()
    ident="facebook/sam2.1-hiera-tiny";rev="da4f09582a0488fcc80d5ec7c828062f6abc0d52"
    processor=Sam2Processor.from_pretrained(ident,revision=rev)
    model=Sam2Model.from_pretrained(ident,revision=rev).eval()
    source=Path(os.environ["FACE_SHEET"]);sheet=Image.open(source).convert("RGB")
    assert abs(sheet.width/sheet.height-1.5)<.015
    report={"status":"running","source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"hair_only_inputs":0,"ai_api_calls":0,"sr_model":"RealESRGAN_x4plus","sam_model":ident,"views":{},"review_only":True,"native_detail_recovered":False}
    def save(): (OUT/"ai_audit.json").write_text(json.dumps(report,indent=2))
    save();review=[]
    for i,n in enumerate(NAMES):
        t0=time.monotonic()
        box0=(EDGES[i]+2,34,EDGES[i+1]-2,270)
        box0=tuple(round(q*(sheet.width/1536 if j%2==0 else sheet.height/1024)) for j,q in enumerate(box0))
        im=sheet.crop(box0);w,h=im.size;im.save(OUT/(n+"_original.png"))
        rgb=np.asarray(im);x=torch.from_numpy(rgb.copy()).permute(2,0,1)[None].float()/255
        with torch.inference_mode(): z=sr(x).clamp(0,1)
        arr=(z[0].permute(1,2,0).cpu().numpy()*255+.5).astype(np.uint8)
        enhanced=Image.fromarray(arr);W,H=enhanced.size;assert (W,H)==(w*4,h*4)
        enhanced.save(OUT/(n+"_ai4x.png"));sc=4096/max(W,H)
        enhanced.resize((round(W*sc),round(H*sc)),Image.Resampling.LANCZOS).save(OUT/(n+"_4k.jpg"),quality=94)
        labels=list(PROMPTS[n]);boxes=[];seeds=[]
        for label in labels:
            l,t,r,b=PROMPTS[n][label];box=[float(l*W),float(t*H),float(r*W),float(b*H)]
            boxes.append(box);seed=np.zeros((H,W),bool);a,c,d,e=[int(round(q)) for q in box];seed[c:e,a:d]=True;seeds.append(seed)
        inputs=processor(images=enhanced,input_boxes=[boxes],return_tensors="pt")
        with torch.inference_mode(): outputs=model(**inputs,multimask_output=True)
        raw=processor.post_process_masks(outputs.pred_masks.cpu(),inputs["original_sizes"])[0].numpy()
        conf=outputs.iou_scores.detach().cpu().numpy()[0]
        assert raw.ndim==4 and raw.shape[0]==len(labels),(n,raw.shape)
        rr,gg,bb=arr.astype(float).transpose(2,0,1)
        # Hair palette excludes dark neutral background and strongly warm skin;
        # ribbon is separately detected from blue source pixels.
        lum=(rr+gg+bb)/3
        hairish=(lum>66)&(rr-gg>=1)&(rr-gg<43)&(gg-bb>-10)&(gg-bb<35)&(rr-bb<65)
        blue=(bb>rr*.98)&(bb>gg*1.12)&(lum>22)&(lum<150)
        overlay=arr.copy();records={};union=np.zeros((H,W),bool)
        for j,label in enumerate(labels):
            seed=seeds[j];color=blue if label=="ribbon" else hairish
            candidates=[]
            for k,pm in enumerate(raw[j]):
                pm=(pm>0)&ndi.binary_dilation(seed,iterations=3)
                if pm.sum()<30:continue
                support=float((pm&color).sum()/pm.sum())
                coverage=float((pm&seed).sum()/max(1,seed.sum()))
                score=.40*float(conf[j,k])+.45*support+.15*min(1,coverage*3)
                candidates.append((score,k,support,pm))
            assert candidates,(n,label,"no SAM result")
            _,k,support,pm=max(candidates,key=lambda q:q[0])
            # Preserve the semantic SAM boundary, but exclude skin/armor pixels.
            pm=pm&color;pm=ndi.binary_closing(pm,iterations=2)
            lab,_=ndi.label(pm);cnt=np.bincount(lab.ravel());cnt[0]=0
            pm=np.isin(lab,np.flatnonzero(cnt>=max(20,int(pm.sum()*.012))))
            assert pm.sum()>30,(n,label,"empty segmented region")
            mask=Image.fromarray(pm.astype(np.uint8)*255);mask.save(OUT/(n+"_"+label+".png"))
            yy,xx=np.where(pm);records[label]={"sam_iou_prediction":float(conf[j,k]),"color_support":support,"bbox4x":[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],"pixel_count":int(pm.sum())}
            if label!="ribbon":union|=pm
            col=np.array([(70,210,160),(255,151,65),(100,150,255),(220,110,210)][j%4]);overlay[pm]=(.65*overlay[pm]+.35*col).astype(np.uint8)
        Image.fromarray(union.astype(np.uint8)*255).save(OUT/(n+"_union.png"))
        report["views"][n]={"native":[w,h],"ai4x":[W,H],"working4k":[round(W*sc),round(H*sc)],"parts":records,"seconds":round(time.monotonic()-t0,2)};save()
        review.append((n,Image.fromarray(overlay)))
    canvas=Image.new("RGB",(3*480,2*540),(32,35,40));draw=ImageDraw.Draw(canvas)
    for i,(n,im) in enumerate(review):
        im.thumbnail((470,510));x=i%3*480;y=i//3*540;canvas.paste(im,(x+(480-im.width)//2,y));draw.text((x+10,y+516),n,fill="white")
    canvas.save(OUT/"ai_parts_review.jpg",quality=94)
    report["status"]="inference_complete";save()
if __name__=="__main__":main()
