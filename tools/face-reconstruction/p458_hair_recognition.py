"""P458: character-neutral 4K hair recognition experiment, CPU only.
No learned non-commercial weights. Depth is relative; directions are axial.
Segmentation is a candidate partition, not semantic ground truth.
"""
import argparse,hashlib,io,json,re,zipfile,sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
import torch
from transformers import AutoImageProcessor,AutoModelForDepthEstimation
from huggingface_hub import snapshot_download
import p457_4k_intake as intake

MODEL="depth-anything/Depth-Anything-V2-Small-hf"
REV="5426e4f0f36572d16453bbda7a8389317b1bef99"
VIEWS=("front","left_facing","right_facing","back","top","underside")
def savejpg(path,arr):
    assert cv2.imwrite(str(path),arr,[cv2.IMWRITE_JPEG_QUALITY,94]),str(path)
def norm(x,m):
    vals=x[m]
    lo,hi=np.percentile(vals,[2,98])
    return np.clip((x-lo)/max(1e-8,hi-lo),0,1)
def depth(rgb,mask,processor,model):
    # Model has its own inference resolution; output is interpolated, never
    # represented as native 4K measured depth or metric cross-view depth.
    im=Image.fromarray(rgb)
    batch=processor(images=im,return_tensors="pt")
    with torch.inference_mode():
        raw=model(**batch).predicted_depth[0].cpu().numpy()
    assert np.isfinite(raw).all() and float(np.ptp(raw))>1e-6
    z=cv2.resize(raw,(mask.shape[1],mask.shape[0]),interpolation=cv2.INTER_CUBIC)
    z=norm(z,mask).astype(np.float32)
    z[~mask]=0
    return z,list(batch["pixel_values"].shape[-2:]),list(raw.shape)
def flow(rgb,mask):
    g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    # Gradient direction is perpendicular to the local strand direction.
    # Combine two smoothing scales in the corrected 4K pixel coordinate grid.
    x=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3)
    y=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3)
    xx=cv2.GaussianBlur(x*x,(0,0),6); yy=cv2.GaussianBlur(y*y,(0,0),6)
    xy=cv2.GaussianBlur(x*y,(0,0),6)
    for a in (xx,yy,xy):
        a[:]=.65*a+.35*cv2.GaussianBlur(a,(0,0),18)
    strength=np.sqrt((xx-yy)**2+4*xy**2)
    coherence=np.clip(strength/(xx+yy+1e-7),0,1)
    theta=np.mod(.5*np.arctan2(2*xy,xx-yy)+np.pi/2,np.pi).astype(np.float32)
    # Silhouette edges are not evidence for internal strands.
    valid=cv2.erode(np.uint8(mask),np.ones((19,19),np.uint8)).astype(bool)
    confidence=coherence*norm(xx+yy,valid)
    confidence[~valid]=0
    theta[~mask]=0
    return theta,confidence
def partition(rgb,mask,z,theta,conf):
    # Generate marker seeds from the observed silhouette distance field.
    # These are geometry candidates, never fixed character-specific regions.
    m=np.uint8(mask);dist=cv2.distanceTransform(m,cv2.DIST_L2,5)
    # Seed search at coarse stride on already measured 4K distances; marker
    # locations are restored to original grid, watershed itself runs at 4K.
    stride=24
    small=dist[::stride,::stride].copy()
    _,comp,stats,cent=cv2.connectedComponentsWithStats(m,8)
    candidates=[]
    for k in range(1,len(stats)):
        if stats[k,4]<max(64,mask.size*.00001):continue
        x,y,w,h=stats[k,:4]
        sub=dist[y:y+h,x:x+w].copy();sub[comp[y:y+h,x:x+w]!=k]=0
        _,mx,_,loc=cv2.minMaxLoc(sub)
        if mx>0:candidates.append((x+loc[0],y+loc[1],float(mx)))
    del comp
    # Additional seeds separated by size-relative spacing, not hair type.
    for _ in range(40):
        _,v,_,p=cv2.minMaxLoc(small)
        if v<20:break
        x,y=p[0]*stride,p[1]*stride
        if all((x-a)**2+(y-b)**2>(max(90,.85*v))**2 for a,b,_ in candidates):
            candidates.append((x,y,float(v)))
        cv2.circle(small,p,max(4,round(max(90,.85*v)/stride)),0,-1)
    candidates=sorted(candidates,key=lambda q:-q[2])[:64]
    assert candidates,"no foreground seeds"
    markers=np.zeros(mask.shape,np.int32);markers[~mask]=1
    for i,(x,y,r) in enumerate(candidates,2):
        rr=max(2,min(18,int(r*.12)))
        cv2.circle(markers,(x,y),rr,i,-1)
    markers[~mask]=1
    # Embed axial direction, confidence and depth as watershed feature
    # channels. Adjacent 0/pi tangents remain equivalent.
    feature=np.stack((.5+.5*np.cos(2*theta)*conf,.5+.5*np.sin(2*theta)*conf,z),axis=-1)
    feature=np.uint8(np.clip(feature*255,0,255));del dist,small
    cv2.watershed(feature,markers)
    labels=np.where(mask&(markers>=2),markers-1,0).astype(np.uint16)
    return labels,candidates
def trace(theta,conf,labels,candidates):
    H,W=labels.shape;out=[]
    # Integrate the 4K axial field in both directions. It has no polarity:
    # do not pretend either endpoint is a measured follicle or hair tip.
    for i,(x,y,_) in enumerate(candidates,1):
        if labels[y,x]!=i:continue
        halves=[]
        for sign in (-1,1):
            p=np.array([x,y],float);prev=None;pts=[]
            for _ in range(300):
                ix,iy=np.rint(p).astype(int)
                if not(0<=ix<W and 0<=iy<H) or labels[iy,ix]!=i or conf[iy,ix]<.08:break
                angle=float(theta[iy,ix]);v=np.array([np.cos(angle),np.sin(angle)])
                if prev is None:v*=sign
                elif np.dot(v,prev)<0:v=-v
                if prev is not None:
                    v=.75*v+.25*prev;v/=max(1e-7,np.linalg.norm(v))
                pts.append([round(float(p[0]/(W-1)),6),round(float(p[1]/(H-1)),6)])
                p+=v*12;prev=v
            halves.append(pts)
        path=halves[0][::-1]+halves[1][1:]
        if len(path)>=4:out.append({"segment_id":i,"points_normalized_xy":path,"root_known":False,"tip_known":False})
    return out
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--character",required=True);p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("work/p458"));a=p.parse_args()
    assert re.fullmatch(r"[a-zA-Z0-9_-]+",a.character)
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    intake.OUT=out/"intake";intake.OUT.mkdir(exist_ok=True)
    audit={"revision":"P458","character":a.character,"status":"running","review_only":True,
        "releaseApproved":False,"semantic_verified":False,"geometry_executed":False,"model":MODEL,"model_revision":REV,
        "model_license":"Apache-2.0","device":"cpu","views":{},"no_paid_api":True}
    def write(): (out/"audit.json").write_text(json.dumps(audit,indent=2,allow_nan=False))
    write()
    try:
        torch.set_num_threads(2);cv2.setNumThreads(2)
        with zipfile.ZipFile(a.bundle) as z:
            meta=json.loads(z.read("audit.json"));source=z.read("source.png")
            assert hashlib.sha256(source).hexdigest()==meta["source_sha256"]
            audit["source_sha256"]=meta["source_sha256"]
            cells=sorted(meta["cells"],key=lambda c:c["number"])
            assert [c["number"] for c in cells]==list(range(1,37))
            # Standard template: row 1 hair-on, row 2 bald, row 3 isolated hair.
            for i,n in enumerate(VIEWS):
                for role,row in (("hair_head",0),("bald",1),("groom",2)):
                    cell=cells[6*row+i];data=z.read(f"cells/cell_{cell['number']:02d}.png")
                    assert hashlib.sha256(data).hexdigest()==cell["sha256"]
                    intake.prepare(role+"_"+n,data)
        local=snapshot_download(MODEL,revision=REV,allow_patterns=["README.md","config.json","preprocessor_config.json","model.safetensors"],token=False)
        card=(Path(local)/"README.md").read_text().lower()
        assert re.search(r"(?m)^license:\s*apache-2\.0\s*$",card),"unapproved model license"
        proc=AutoImageProcessor.from_pretrained(local,local_files_only=True,trust_remote_code=False)
        model=AutoModelForDepthEstimation.from_pretrained(local,local_files_only=True,trust_remote_code=False,use_safetensors=True).to("cpu").eval()
        montage=[]
        for n in VIEWS:
            stem="groom_"+n
            rgb=cv2.cvtColor(cv2.imread(str(intake.OUT/"png_4k"/(stem+".png"))),cv2.COLOR_BGR2RGB)
            mask=cv2.imread(str(intake.OUT/"masks"/(stem+".png")),0)>127
            assert max(mask.shape)==4096 and .005<float(mask.mean())<.95
            neutral=rgb.copy();neutral[~mask]=128
            z,model_input,raw_shape=depth(neutral,mask,proc,model)
            theta,conf=flow(rgb,mask)
            labels,seeds=partition(rgb,mask,z,theta,conf)
            paths=trace(theta,conf,labels,seeds)
            hsv=np.zeros((*mask.shape,3),np.uint8)
            hsv[:,:,0]=np.uint8(theta*179/np.pi);hsv[:,:,1]=np.uint8(conf*255)
            hsv[:,:,2]=np.where(mask,200,0)
            flow_bgr=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
            dep=cv2.applyColorMap(np.uint8(z*255),cv2.COLORMAP_TURBO);dep[~mask]=0
            colors=np.random.default_rng(458).integers(50,255,(len(seeds)+1,3),dtype=np.uint8);colors[0]=0
            seg=colors[labels];overlay=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)
            overlay[~mask]=35
            overlay[labels>0]=(.55*overlay[labels>0]+.45*seg[labels>0]).astype(np.uint8)
            for path in paths:
                pts=np.rint(np.asarray(path["points_normalized_xy"])*[mask.shape[1]-1,mask.shape[0]-1]).astype(np.int32)
                cv2.polylines(overlay,[pts],False,(255,255,255),4,cv2.LINE_AA)
            original=cv2.cvtColor(neutral,cv2.COLOR_RGB2BGR)
            for tag,img in (("source",original),("flow",flow_bgr),("depth",dep),("segments",seg),("overlay",overlay)):
                savejpg(out/(n+"_"+tag+".jpg"),img)
                montage.append((Image.fromarray(cv2.cvtColor(cv2.resize(img,(512,512),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)),n+" "+tag))
            # Quantized machine-readable full-grid maps; no model weights stored.
            for tag,img in (("axis",np.uint16(theta/np.pi*65535)),("confidence",np.uint8(conf*255)),("relative_depth",np.uint16(z*65535)),("region_id",labels)):
                assert cv2.imwrite(str(out/(n+"_"+tag+".png")),img,[cv2.IMWRITE_PNG_COMPRESSION,4])
            (out/(n+"_paths.json")).write_text(json.dumps({"size_xy":list(mask.shape[::-1]),"paths":paths,"semantic_labels":None,"cross_view_correspondence":False}))
            audit["views"][n]={"image_shape":list(mask.shape),"depth_input_shape":model_input,"raw_depth_shape":raw_shape,
                "relative_depth_not_metric":True,"mask_pixels":int(mask.sum()),"candidate_regions":len(np.unique(labels[labels>0])),
                "partition_coverage":float((labels>0).sum()/mask.sum()),"flow_confident_fraction":float((conf[mask]>.2).mean()),
                "traced_paths":len(paths),"quality_verified":False}
            write();print(n,audit["views"][n],flush=True)
        board=Image.new("RGB",(5*512,6*536),(38,38,38));draw=ImageDraw.Draw(board)
        for i,(im,label) in enumerate(montage):
            x=i%5*512;y=i//5*536;board.paste(im,(x,y));draw.text((x+5,y+515),label,fill="white")
        board.save(out/"p458_recognition_review.jpg",quality=94)
        audit["status"]="recognition_review_complete";write()
    except Exception as e:
        audit["status"]="failure";audit["error"]=repr(e);write();raise
if __name__=="__main__":main()
