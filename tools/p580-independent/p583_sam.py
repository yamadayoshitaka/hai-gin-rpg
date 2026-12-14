"""SAM2 prompted segmentation of registered hair-only originals."""
import sys,json
from pathlib import Path
import cv2,numpy as np,torch
from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor
from masks import extract,head_silhouette
source,model,srmodel=map(Path,sys.argv[1:])
out=source/"sam_masks";out.mkdir(exist_ok=True)
predictor=SAM2ImagePredictor(build_sam2("configs/sam2.1/sam2.1_hiera_t.yaml",str(model),device="cpu"))
sr=cv2.dnn_superres.DnnSuperResImpl_create();sr.readModel(str(srmodel));sr.setModel("fsrcnn",4)
audit={}
for c in json.loads((source/"registration_review.json").read_text())["cells"]:
    if not c["geometry_reference"] or c["group"] not in ("hair","bald"):continue
    group=c["group"];name=c["direction"];img=cv2.imread(str(source/c["file"]))
    if img is None:raise ValueError(c["file"])
    if max(img.shape[:2])<1024:img=sr.upsample(img)
    h,w=img.shape[:2];s=4096/max(h,w)
    img=cv2.resize(img,(round(w*s),round(h*s)),interpolation=cv2.INTER_LANCZOS4)
    rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
    seed,_=head_silhouette(rgb) if group=='bald' else extract(rgb)
    h,w=seed.shape
    small=cv2.resize(rgb,(round(w*1024/max(h,w)),round(h*1024/max(h,w))))
    sh,sw=small.shape[:2]
    m=cv2.resize(seed,(sw,sh),interpolation=cv2.INTER_NEAREST)>0
    y,x=np.where(m);box=np.array([x.min(),y.min(),x.max(),y.max()])
    dist=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)
    points=[]
    for _ in range(6):
        _,v,_,p=cv2.minMaxLoc(dist)
        if v<3:break
        points.append(p);cv2.circle(dist,p, max(12,int(v)),0,-1)
    if not points:raise ValueError("No hair prompts "+name)
    labels=[1]*len(points)
    for p in [(0,0),(sw-1,0),(0,sh-1),(sw-1,sh-1)]:
        if not m[p[1],p[0]]:points.append(p);labels.append(0)
    with torch.inference_mode():
        predictor.set_image(small)
        masks,scores,_=predictor.predict(point_coords=np.array(points),point_labels=np.array(labels),box=box,multimask_output=True)
    masks=np.asarray(masks)>0.5
    m=np.asarray(m,dtype=bool)
    def rank(a):
        return float((a&m).sum()/max(1,(a|m).sum()))
    i=max(range(len(masks)),key=lambda j:rank(masks[j]))
    overlap=rank(masks[i])
    if overlap<.55:raise ValueError("SAM foreground disagreement "+name)
    mask=cv2.resize(masks[i].astype(np.uint8)*255,(w,h),interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(str(out/(group+"_"+name+".png")),mask)
    cv2.imwrite(str(out/(name+"_cutout.jpg")),np.where(mask[:,:,None]>0,img,255).astype(np.uint8))
    audit[group+"_"+name]={"sam_score":float(scores[i]),"foreground_iou":overlap,"semantic_verified":False}
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
if any(sum(k.startswith(g+"_") for k in audit)<4 for g in ("hair","bald")):raise ValueError("Insufficient hair views")
