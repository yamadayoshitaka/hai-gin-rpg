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
# Lucia-specific review anchors manually traced on the intact original six
# portraits. They supplement SAM and are NOT a reusable character mesh.
# Coordinates are in the original portrait crop, normalized by image size.
ANCHORS={
"front":{
"fringe_left":[(.48,.10),(.42,.12),(.32,.19),(.26,.31),(.23,.44),(.26,.54),(.30,.48),(.32,.38),(.36,.29),(.43,.20),(.49,.16)],
"fringe_right":[(.51,.10),(.58,.12),(.67,.20),(.73,.33),(.76,.46),(.73,.55),(.69,.47),(.66,.36),(.62,.28),(.56,.20),(.50,.16)],
"sideburn_left":[(.24,.34),(.30,.43),(.32,.55),(.29,.68),(.27,.79),(.28,.87),(.25,.99),(.21,.99),(.23,.88),(.23,.76),(.22,.64),(.20,.49)],
"sideburn_right":[(.76,.34),(.70,.42),(.68,.55),(.71,.68),(.73,.79),(.71,.89),(.74,.99),(.79,.99),(.77,.88),(.78,.76),(.79,.64),(.80,.49)]},
"left45":{
"sideburn_left":[(.14,.31),(.21,.38),(.24,.57),(.21,.72),(.23,.85),(.26,.99),(.21,.99),(.18,.86),(.17,.74),(.15,.57)],
"ear_cover":[(.55,.23),(.67,.28),(.73,.38),(.73,.47),(.68,.49),(.62,.43),(.56,.34)],
"nape":[(.75,.44),(.86,.47),(.87,.58),(.81,.65),(.74,.66),(.70,.60)]},
"left90":{
"sideburn_left":[(.20,.22),(.32,.22),(.43,.36),(.49,.48),(.51,.59),(.44,.70),(.36,.85),(.29,.99),(.24,.99),(.30,.85),(.35,.72),(.37,.59),(.31,.45),(.25,.32)],
"ear_cover":[(.38,.26),(.49,.28),(.63,.36),(.66,.41),(.59,.45),(.53,.40),(.48,.35),(.45,.49),(.49,.58),(.45,.64),(.40,.55),(.39,.42)],
"nape":[(.67,.40),(.79,.41),(.87,.48),(.84,.57),(.78,.64),(.71,.66),(.67,.60),(.63,.48)],
"braid":[(.48,.06),(.61,.08),(.70,.14),(.79,.23),(.89,.30),(.98,.35),(.97,.43),(.88,.47),(.78,.39),(.70,.31),(.62,.21),(.55,.13)]},
"back":{
"sideburn_left":[(.16,.40),(.22,.43),(.25,.59),(.26,.72),(.31,.88),(.27,.90),(.22,.76),(.18,.64),(.15,.53)],
"sideburn_right":[(.84,.40),(.78,.43),(.75,.59),(.74,.72),(.69,.88),(.73,.90),(.78,.76),(.82,.64),(.85,.53)],
"nape":[(.25,.46),(.38,.44),(.50,.48),(.62,.44),(.75,.46),(.76,.56),(.68,.64),(.60,.65),(.50,.61),(.40,.65),(.32,.63),(.24,.55)],
"bun":[(.28,.30),(.40,.27),(.60,.27),(.72,.32),(.78,.43),(.70,.50),(.62,.53),(.49,.54),(.36,.51),(.26,.44)],
"braid_left":[(.15,.20),(.27,.24),(.41,.34),(.49,.42),(.40,.48),(.30,.46),(.18,.38),(.12,.28)],
"braid_right":[(.85,.20),(.73,.24),(.59,.34),(.51,.42),(.60,.48),(.70,.46),(.82,.38),(.88,.28)]},
"right90":{
"sideburn_right":[(.80,.22),(.68,.22),(.57,.36),(.51,.48),(.49,.59),(.56,.70),(.64,.85),(.71,.99),(.76,.99),(.70,.85),(.65,.72),(.63,.59),(.69,.45),(.75,.32)],
"ear_cover":[(.62,.26),(.51,.28),(.37,.36),(.34,.41),(.41,.45),(.47,.40),(.52,.35),(.55,.49),(.51,.58),(.55,.64),(.60,.55),(.61,.42)],
"nape":[(.33,.40),(.21,.41),(.13,.48),(.16,.57),(.22,.64),(.29,.66),(.33,.60),(.37,.48)],
"braid":[(.52,.06),(.39,.08),(.30,.14),(.21,.23),(.11,.30),(.02,.35),(.03,.43),(.12,.47),(.22,.39),(.30,.31),(.38,.21),(.45,.13)]},
"right45":{
"sideburn_check":[(.14,.31),(.21,.38),(.24,.57),(.21,.72),(.23,.85),(.26,.99),(.21,.99),(.18,.86),(.17,.74),(.15,.57)],
"ear_cover":[(.55,.23),(.67,.28),(.73,.38),(.73,.47),(.68,.49),(.62,.43),(.56,.34)],
"nape":[(.75,.44),(.86,.47),(.87,.58),(.81,.65),(.74,.66),(.70,.60)]}}
def anchor_mask(poly,W,H):
    pic=Image.new("L",(W,H));ImageDraw.Draw(pic).polygon([(round(x*(W-1)),round(y*(H-1))) for x,y in poly],fill=255)
    return np.asarray(pic)>0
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
        anchors=ANCHORS.get(n,{}) if source.name=="lucia_sheet.png" else {}
        prompts=dict(PROMPTS[n])
        for label,poly in anchors.items():
            p=np.array(poly);l,t=p.min(axis=0);r,b=p.max(axis=0)
            prompts[label]=(max(0,l-.025),max(0,t-.025),min(1,r+.025),min(1,b+.025))
        labels=list(prompts);boxes=[];seeds=[]
        for label in labels:
            l,t,r,b=prompts[label];box=[float(l*W),float(t*H),float(r*W),float(b*H)]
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
            anchor=anchor_mask(anchors[label],W,H) if label in anchors else None
            candidates=[]
            for k,pm in enumerate(raw[j]):
                pm=(pm>0)&ndi.binary_dilation(seed,iterations=3)
                if pm.sum()<30:continue
                support=float((pm&color).sum()/pm.sum())
                coverage=float((pm&seed).sum()/max(1,seed.sum()))
                if anchor is not None:
                    overlap=float((pm&anchor).sum()/max(1,(pm|anchor).sum()))
                    score=.30*float(conf[j,k])+.60*overlap+.10*support
                else:score=.40*float(conf[j,k])+.45*support+.15*min(1,coverage*3)
                candidates.append((score,k,support,pm))
            assert candidates,(n,label,"no SAM result")
            _,k,support,pm=max(candidates,key=lambda q:q[0])
            # Preserve the semantic SAM boundary, but exclude skin/armor pixels.
            sam=pm.copy()
            if anchor is not None:
                # Keep reviewed hair cores and refine the edge with SAM
                # evidence in a narrow band. Lightness/color is NOT a hard
                # gate for pale wisps or shaded nape. Do not invent a broad
                # region beyond the manually observed boundary.
                band=max(3,round(min(W,H)*.008))
                inner=ndi.binary_erosion(anchor,iterations=band)
                outer=ndi.binary_dilation(anchor,iterations=band)
                pm=inner|(sam&outer)
                pm=ndi.binary_closing(pm,iterations=2)
            else:
                # For unreviewed masks use color only to seed components;
                # propagate through the semantic connected region.
                seed0=sam&color
                if label=="ribbon":pm=seed0
                else:pm=ndi.binary_propagation(seed0,mask=sam)
                pm=ndi.binary_closing(pm,iterations=2)
            lab,_=ndi.label(pm);cnt=np.bincount(lab.ravel());cnt[0]=0
            pm=np.isin(lab,np.flatnonzero(cnt>=max(8,int(pm.sum()*.003))))
            assert pm.sum()>30,(n,label,"empty segmented region")
            mask=Image.fromarray(pm.astype(np.uint8)*255);mask.save(OUT/(n+"_"+label+".png"))
            yy,xx=np.where(pm);records[label]={"sam_iou_prediction":float(conf[j,k]),"color_support":support,"manual_original_boundary_hint":anchor is not None,"recovered_from_color_rejection":int((pm&~color).sum()),"bbox4x":[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],"pixel_count":int(pm.sum())}
            if label!="ribbon":union|=pm
            colors={"nape":(255,175,40),"ear_cover":(50,210,245),"sideburn_left":(240,80,190),"sideburn_right":(240,80,190),"fringe_left":(90,240,100),"fringe_right":(90,240,100),"braid":(150,105,255),"braid_left":(150,105,255),"braid_right":(150,105,255),"bun":(250,120,60)}
            col=np.array(colors.get(label,(70,210,160)));overlay[pm]=(.65*overlay[pm]+.35*col).astype(np.uint8)
        Image.fromarray(union.astype(np.uint8)*255).save(OUT/(n+"_union.png"))
        report["views"][n]={"native":[w,h],"ai4x":[W,H],"working4k":[round(W*sc),round(H*sc)],"parts":records,"seconds":round(time.monotonic()-t0,2)};save()
        review.append((n,Image.fromarray(overlay)))
    canvas=Image.new("RGB",(3*480,2*540),(32,35,40));draw=ImageDraw.Draw(canvas)
    for i,(n,im) in enumerate(review):
        im.thumbnail((470,510));x=i%3*480;y=i//3*540;canvas.paste(im,(x+(480-im.width)//2,y));draw.text((x+10,y+516),n,fill="white")
    canvas.save(OUT/"ai_parts_review.jpg",quality=94)
    from p398_input_restore import restore_sheet
    restore_sheet(source,sheet,sr)
    report["status"]="inference_complete";report["manual_original_boundary_hints"]=source.name=="lucia_sheet.png";report["color_only_hair_gate"]=False;save()
if __name__=="__main__":main()
