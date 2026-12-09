"""P471: actual public pretrained depth inference + image registration.
CPU-only. No old scalp groom code, no generated source views.
"""
import os,json,hashlib,time
from pathlib import Path
import numpy as np
import cv2
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
import torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
O=Path(os.environ.get("GROOM_OUT","work/p471"));O.mkdir(parents=True,exist_ok=True)
src=Path(os.environ["GROOM_SHEET"])
MODEL="depth-anything/Depth-Anything-V2-Small-hf"
A={"revision":"P471","model":MODEL,"license":"Apache-2.0","source_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"character":os.environ.get("CHARACTER_ID"),"device":"cpu","relative_depth_not_metric":True,"hairdeck":{"executed":False,"reason":"requires supported GPU and gated SAM3/DINOv3 weights; no credential or paid runner provisioned"},"views":{},"native_detail_increased":False,"inference_complete":False}
def save(): (O/"analysis.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
torch.set_num_threads(4);cv2.setNumThreads(2)
processor=AutoImageProcessor.from_pretrained(MODEL)
model=AutoModelForDepthEstimation.from_pretrained(MODEL,use_safetensors=True).eval().to("cpu")
A["model_revision"]=getattr(model.config,"_commit_hash",None)
A["torch_version"]=str(torch.__version__)
im=np.asarray(Image.open(src).convert("RGB"))
def edges(axis):
    white=(im.min(2)>235)&(np.ptp(im.astype(np.int16),axis=2)<18)
    rate=white.mean(axis=axis);ix=np.flatnonzero(rate>.72);groups=np.split(ix,np.where(np.diff(ix)>1)[0]+1)
    candidates=[int(np.mean(g)) for g in groups if len(g)]
    n=len(rate);return [0]+[min([c for c in candidates if abs(c-j*n/6)<.045*n],key=lambda c:abs(c-j*n/6),default=round(j*n/6)) for j in range(1,6)]+[n]
xs=edges(0);ys=edges(1)
A["grid"]={"x":xs,"y":ys,"size":list(im.shape[:2][::-1])}
S=512
def crop(row,col):
    x,y=xs[col],ys[row];w=xs[col+1]-x;h=ys[row+1]-y
    mx=max(2,round(w*.019));my=max(2,round(h*.019))
    raw=im[y+my:y+h-my,x+mx:x+w-mx]
    assert min(raw.shape[:2])>64
    rgb=cv2.resize(raw,(S,S),interpolation=cv2.INTER_CUBIC)
    r,g,b=np.moveaxis(rgb.astype(np.int16),2,0);green=(g>85)&(g-np.maximum(r,b)>28)
    mask=~green;mask[:2]=False;mask[-2:]=False;mask[:,:2]=False;mask[:,-2:]=False
    lab,k=ndi.label(mask);cnt=np.bincount(lab.ravel());cnt[0]=0
    mask=np.isin(lab,np.flatnonzero(cnt>=12))
    assert .015<mask.mean()<.95
    return rgb,mask,list(raw.shape[:2][::-1])
def depth(rgb,m):
    # neutralize background before inference, no background texture copied
    clean=rgb.copy();clean[~m]=[112,112,112]
    with torch.inference_mode():
        inp=processor(images=Image.fromarray(clean),return_tensors="pt")
        pred=model(**inp).predicted_depth
        pred=torch.nn.functional.interpolate(pred.unsqueeze(1),size=(S,S),mode="bicubic",align_corners=False)[0,0].cpu().numpy()
    assert np.isfinite(pred).all() and np.ptp(pred[m])>1e-5
    return pred.astype(np.float32)
def bb(m):
    y,x=np.where(m);return x.min(),y.min(),x.max()+1,y.max()+1
def warp(arr,M,nearest=False):
    return cv2.warpAffine(arr,M,(S,S),flags=cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR)
def match(a,ma,b,mb):
    # Search actual image feature correspondences and masked template matches.
    # Return explicit registration confidence; no unreported fallback.
    g1=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY);g2=cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
    sift=cv2.SIFT_create(nfeatures=2500,contrastThreshold=.012)
    k1,d1=sift.detectAndCompute(g1,ma.astype(np.uint8)*255);k2,d2=sift.detectAndCompute(g2,mb.astype(np.uint8)*255)
    candidates=[]
    if d1 is not None and d2 is not None and len(d2)>1:
        pairs=cv2.BFMatcher().knnMatch(d1,d2,k=2)
        good=[p for p,q in pairs if p.distance<.76*q.distance]
        if len(good)>=6:
            aa=np.float32([k1[p.queryIdx].pt for p in good]);bb2=np.float32([k2[p.trainIdx].pt for p in good])
            M,ins=cv2.estimateAffinePartial2D(aa,bb2,ransacReprojThreshold=5,maxIters=3000)
            if M is not None and ins is not None and ins.sum()>=5 and .55<np.linalg.norm(M[:,0])<1.6:
                candidates.append((M,"SIFT_RANSAC",int(ins.sum())))
    x0,y0,x1,y1=bb(ma);patch=a[y0:y1,x0:x1];pm=ma[y0:y1,x0:x1]
    for scale in np.linspace(.62,1.32,20):
        w=round(patch.shape[1]*scale);h=round(patch.shape[0]*scale)
        if min(w,h)<16 or max(w,h)>S:continue
        p=cv2.resize(patch,(w,h));mm=cv2.resize(pm.astype(np.uint8),(w,h),interpolation=cv2.INTER_NEAREST)
        score=cv2.matchTemplate(b,p,cv2.TM_SQDIFF_NORMED,mask=mm)
        score[~np.isfinite(score)]=1e6
        _,_,(x,y),_=cv2.minMaxLoc(score)
        candidates.append((np.array([[scale,0,x-scale*x0],[0,scale,y-scale*y0]],np.float64),"masked_template",0))
    best=None
    for M,method,inliers in candidates:
        moved=warp(ma.astype(np.uint8),M,True)>0
        inside=moved&mb
        if inside.sum()<100:continue
        cov=float(inside.sum()/max(1,moved.sum()))
        diff=np.abs(warp(a,M).astype(np.float32)-b.astype(np.float32)).mean(2)/255
        err=float(np.median(diff[inside]));objective=err+.6*(1-cov)
        if best is None or objective<best[0]:best=(objective,M,method,inliers,cov,err)
    if best is None:return None,{"accepted":False,"reason":"no image registration"}
    _,M,method,inliers,cov,err=best
    rec={"method":method,"inliers":inliers,"foreground_overlap":cov,"median_rgb_error":err,"matrix":M.tolist(),"accepted":bool(cov>.90 and err<.19)}
    return M,rec
names=["front","left","right","back","top","bottom"];data={}
board=Image.new("RGB",(6*256,4*276),(34,34,34));draw=ImageDraw.Draw(board)
for col,n in enumerate(names):
    rec={};d={}
    for row,k in enumerate(("full","bald","hair")):
        rgb,m,native=crop(row,col);dep=depth(rgb,m);d[k]=(rgb,m,dep)
        rec[k]={"native_size":native,"model_input_size":[S,S],"foreground_fraction":float(m.mean()),"depth_min":float(dep[m].min()),"depth_max":float(dep[m].max())}
        lo,hi=np.quantile(dep[m],[.02,.98]);norm=np.uint8(np.clip((dep-lo)/max(1e-6,hi-lo),0,1)*255)
        heat=cv2.cvtColor(cv2.applyColorMap(norm,cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB);heat[~m]=32
        img=Image.fromarray(heat).resize((256,256));board.paste(img,(col*256,row*276));draw.text((col*256+4,row*276+258),n+" "+k,fill="white")
    fr,fm,fd=d["full"];hr,hm,hd=d["hair"];br,bm,bd=d["bald"]
    # Masked hair-only to full registration; skin-only registration from
    # lower bald face/neck, which should be unchanged between source rows.
    MH,hrec=match(hr,ndi.binary_erosion(hm,iterations=3),fr,fm)
    x0,y0,x1,y1=bb(bm);skin=bm.copy();skin[:round(y0+.49*(y1-y0))]=False;skin=ndi.binary_erosion(skin,iterations=3)
    MB,brec=match(br,skin,fr,fm)
    rec["hair_alignment"]=hrec;rec["bald_alignment"]=brec
    aligned=np.zeros_like(fm)
    if MH is not None:
        aligned=(warp(hm.astype(np.uint8),MH,True)>0)&fm
    # clean actual full colour evidence; hair mask intersection with foreground
    overlay=fr.copy();overlay[aligned]=(overlay[aligned]*.65+np.array([45,180,255])*.35).astype(np.uint8)
    board.paste(Image.fromarray(overlay).resize((256,256)),(col*256,3*276));draw.text((col*256+4,3*276+258),n+" hair reg "+str(hrec["accepted"]),fill="white")
    # OpenCV flow evidence (local orientation, not true 3D strand).
    gray=cv2.cvtColor(fr,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    gx=cv2.Sobel(gray,-1,1,0);gy=cv2.Sobel(gray,-1,0,1)
    jxx=cv2.GaussianBlur(gx*gx,(0,0),3);jyy=cv2.GaussianBlur(gy*gy,(0,0),3);jxy=cv2.GaussianBlur(gx*gy,(0,0),3)
    flow=(.5*np.arctan2(2*jxy,jxx-jyy)+np.pi/2).astype(np.float32)
    np.savez_compressed(O/(n+".npz"),rgb=fr,full_mask=fm,hair_mask=aligned,bald_mask=bm,depth=fd,bald_depth=bd,hair_only_depth=hd,flow=flow,MB=np.eye(2,3) if MB is None else MB)
    A["views"][n]=rec;save();print("DEPTH_INFERRED",n, hrec,brec,flush=True)
board.save(O/"P471_depth_analysis.jpg",quality=92)
A["inference_complete"]=True;A["inferred_maps"]=18;save()
print("P471_DEPTH_COMPLETE",flush=True)
