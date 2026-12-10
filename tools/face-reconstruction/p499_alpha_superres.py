"""P499 free CPU super-resolution, alpha-aware source preparation.
Native dimensions and source pixels are immutable. AI upscaling is a
derived working image, not proof of recovered original detail.
"""
import argparse,hashlib,json,zipfile,io,math
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageOps
MODEL_BLOB="64b4911c7ae590af775327722aa06347961225d4"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,a):p.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(a).save(p,compress_level=3)
def alpha_candidate(rgb,kind):
    # For detail views filled with skin, preserve the entire source.
    if kind=="detail":return np.full(rgb.shape[:2],255,np.uint8),"opaque_detail"
    h,w=rgb.shape[:2];lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
    # Estimate the local backdrop from side borders, not from the
    # entire image. Green key takes precedence when present.
    edge=np.concatenate((rgb[:max(2,h//40)].reshape(-1,3),rgb[:,:max(2,w//40)].reshape(-1,3),rgb[:,-max(2,w//40):].reshape(-1,3)))
    e=edge.astype(np.int16);green=(e[:,1]-np.maximum(e[:,0],e[:,2])>45)&(e[:,1]>90)
    a=rgb.astype(np.int16)
    if green.mean()>.40:
        ex=a[:,:,1]-np.maximum(a[:,:,0],a[:,:,2]);alpha=np.uint8(np.clip((80-ex)/55.,0,1)*255)
        return alpha,"green_key_candidate"
    # Use chroma/color distance to probable border backdrop; retain
    # ambiguous foreground, then refine with GrabCut. No blind erosion.
    edge_lab=cv2.cvtColor(edge[None],cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    bg=np.median(edge_lab,axis=0);dist=np.linalg.norm(lab-bg,axis=2)
    mask=np.full((h,w),cv2.GC_PR_FGD,np.uint8)
    mask[dist<12]=cv2.GC_PR_BGD
    mask[dist<5]=cv2.GC_BGD
    mask[dist>38]=cv2.GC_FGD
    if not np.any(mask==cv2.GC_FGD) or not np.any(mask==cv2.GC_BGD):
        return np.full((h,w),255,np.uint8),"unresolved_background"
    try:
        cv2.grabCut(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),mask,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_MASK)
        fg=np.isin(mask,[cv2.GC_FGD,cv2.GC_PR_FGD])
        alpha=np.uint8(fg)*255
        return alpha,"grabcut_candidate"
    except cv2.error:return np.full((h,w),255,np.uint8),"unresolved_background"
def read_inputs(a):
    if a.bundle:
        # Registered original bundle, explicitly a smoke test, not a
        # claim that new 60-slot sheets are complete.
        assert a.character=="lucia"
        with zipfile.ZipFile(a.bundle) as z:
            for key,n,kind in [("bald/front",7,"silhouette"),("hair/front",13,"silhouette"),("assy/front",1,"silhouette"),("bald/eyes_open",31,"detail")]:
                raw=z.read("cells/cell_%02d.png"%n)
                yield key,np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA")),kind,hashlib.sha256(raw).hexdigest()
    else:
        manifest=json.loads((a.input_dir/"candidate_manifest.json").read_text())
        assert manifest["character"]==a.character and manifest["schema"]=="p499-native-candidates-v1"
        for key,rec in sorted(manifest["slots"].items()):
            assert all(x not in key for x in ("..","\\"))
            p=a.input_dir/rec["path"];assert p.resolve().is_relative_to(a.input_dir.resolve()) and sha(p)==rec["sha256"]
            with Image.open(p) as im:
                assert list(im.size)==rec["native_size"]
                yield key,np.asarray(im.convert("RGBA")),rec["kind"],sha(p)
def main():
    p=argparse.ArgumentParser();p.add_argument("--character",required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--long-edge",type=int,default=4096)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument("--bundle",type=Path);g.add_argument("--input-dir",type=Path);a=p.parse_args()
    assert 512<=a.long_edge<=4096
    b=a.model.read_bytes();assert hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==MODEL_BLOB,"model checksum mismatch"
    cv2.setNumThreads(4)
    sr=cv2.dnn_superres.DnnSuperResImpl_create();sr.readModel(str(a.model));sr.setModel("fsrcnn",4)
    a.out.mkdir(parents=True,exist_ok=True);records={};thumbs=[];blocked={}
    for key,rgba,kind,digest in read_inputs(a):
        h,w=rgba.shape[:2];rgb=rgba[:,:,:3].copy();alpha=rgba[:,:,3].copy()
        low_resolution=min(h,w)<64
        if min(h,w)<16:
            blocked[key]={"reason":"native_short_edge_below_16","native_size":[w,h],"source_sha256":digest,"accepted_for_geometry":False};print("P501_BLOCKED_SLOT",key,blocked[key],flush=True);continue
        if low_resolution:print("P501_REVIEW_ONLY_LOW_RES",key,[w,h],flush=True)
        if alpha.min()==255:alpha,method=alpha_candidate(rgb,kind)
        else:method="supplied_alpha_candidate"
        # Preserve source alpha; its semantic correctness still requires review.
        # Do not feed transparent black or green spill to super-res.
        # Fill transparent color from nearest supported foreground.
        fg=alpha>=128
        if not fg.any():raise ValueError("empty foreground: "+key)
        if not fg.all():
            from scipy.ndimage import distance_transform_edt
            inds=distance_transform_edt(~fg,return_distances=False,return_indices=True)
            rgb_filled=rgb[inds[0],inds[1]]
            rgb_filled[fg]=rgb[fg]
        else:rgb_filled=rgb
        ai=cv2.cvtColor(sr.upsample(cv2.cvtColor(rgb_filled,cv2.COLOR_RGB2BGR)),cv2.COLOR_BGR2RGB)
        assert ai.shape[:2]==(h*4,w*4),"AI model output mismatch"
        scale=a.long_edge/max(h,w);size=(max(1,round(w*scale)),max(1,round(h*scale)))
        work=cv2.resize(ai,size,interpolation=cv2.INTER_LANCZOS4 if max(ai.shape[:2])<a.long_edge else cv2.INTER_AREA)
        aa=cv2.resize(alpha,size,interpolation=cv2.INTER_LINEAR)
        m=np.uint8(aa>=128)*255
        dest=a.out/key;dest.mkdir(parents=True,exist_ok=True)
        save(dest/"source_rgb.png",rgb);save(dest/"source_alpha.png",alpha);save(dest/"source_rgba.png",np.dstack((rgb,alpha)))
        save(dest/"working_rgba.png",np.dstack((work,aa)));save(dest/"working_mask.png",m)
        # Measure in native-image coordinates; contours remain anchored
        # to source mask, no fabricated new landmarks.
        contours,_=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        rails=[(c[:,0,:]/np.array([size[0]/w,size[1]/h])).round(4).tolist() for c in contours if len(c)>=3]
        (dest/"contours.json").write_text(json.dumps({"units":"native pixels","contours":rails,"observed_native_detail_increased":False}))
        down=cv2.resize(work,(w,h),interpolation=cv2.INTER_AREA);back=cv2.resize(aa,(w,h),interpolation=cv2.INTER_AREA)>=128
        union=(fg|back).sum();iou=float((fg&back).sum()/max(1,union))
        core=cv2.erode(np.uint8(fg),np.ones((3,3),np.uint8))>0
        if not core.any():core=fg
        mae=float(np.mean(abs(down.astype(float)-rgb)[core]))
        rec={"source_sha256":digest,"native_size":[w,h],"ai_size":[w*4,h*4],"working_size":list(size),"model":"FSRCNN x4","native_detail_recovered":False,"extra_interpolation":max(w*4,h*4)<a.long_edge,"alpha_method":method,"alpha_foreground_fraction":float(fg.mean()),"alpha_roundtrip_iou":iou,"rgb_roundtrip_mae":mae,"native_short_edge_below_64":low_resolution,"numeric_review_pass":bool(iou>=.98 and mae<=12 and method!="unresolved_background" and not low_resolution),"semantic_review_required":True,"accepted_for_geometry":False}
        records[key]=rec
        # JPG only for human reviews; processing never reads JPG.
        def comp(r,a):
            bg=np.full_like(r,48);f=a[:,:,None].astype(np.float32)/255
            return Image.fromarray(np.uint8(r*f+bg*(1-f)))
        pair=Image.new("RGB",(640,350),(30,34,40));d=ImageDraw.Draw(pair)
        for i,im in enumerate((comp(rgb,alpha),comp(work,aa))):
            im=ImageOps.contain(im,(310,300));pair.paste(im,(i*320+(320-im.width)//2,24))
        d.text((5,5),key+"  native -> FSRCNN + working",fill="white")
        d.text((5,326),f"{w}x{h} -> {size[0]}x{size[1]}  mask IoU={iou:.3f}  MAE={mae:.2f}",fill="white")
        pair.save(dest/"review.jpg",quality=94);thumbs.append(pair)
        print("P499_SLOT",key,rec,flush=True)
    assert records
    cols=2;sheet=Image.new("RGB",(640*cols,350*math.ceil(len(thumbs)/cols)),(30,34,40))
    for i,im in enumerate(thumbs):sheet.paste(im,(i%cols*640,i//cols*350))
    sheet.save(a.out/"review.jpg",quality=90)
    report={"revision":"P499","character":a.character,"mode":"registered_bundle_smoke" if a.bundle else "candidate_preprocess","slots":records,"blocked_slots":blocked,"count":len(records),"native_detail_recovered":False,"geometry_started":False,"releaseApproved":False,"geometry_gate":"WAITING_FOR_COMPLETE_SEMANTIC_APPROVAL"}
    (a.out/"audit.json").write_text(json.dumps(report,indent=2))
    print("P499_PREPROCESS_COMPLETE",len(records),flush=True)
if __name__=="__main__":main()
