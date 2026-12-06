"""P387: fail-closed input quality gate; native pixels only."""
import os, sys, json, hashlib, traceback
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
import numpy as np
from scipy import ndimage as ndi
O=Path("work/p387"); O.mkdir(parents=True,exist_ok=True)
S=Path(os.environ["FACE_SHEET"])
N=("front","left45","left90","back","right90","right45")
P=("top","under","fringe","sideburn_left","sideburn_right","braid_left","braid_right","rear_ornament")
def boxes():
    q={"identity":(0,0,377,548)}
    for prefix,e,y0,y1 in (("hair",[378,567,761,958,1150,1346,1536],34,270),("bald",[379,506,623,736,850,963,1073],340,494)):
        for i,n in enumerate(N):q[prefix+"_"+n]=(e[i]+2,y0,e[i+1]-2,y1)
    for i,n in enumerate(("joy","anger","sadness","fun","surprise","confusion","shy","resolve")):
        e=[1076,1190,1307,1424,1536];y0,y1=(340,483) if i<4 else (514,659);j=i%4
        q["expr_"+n]=(e[j]+2,y0,e[j+1]-2,y1)
    e=[379,526,660,798,932,1073]
    for i,n in enumerate("AIUEO"):q["viseme_"+n]=(e[i]+2,565,e[i+1]-2,689)
    e=[4,121,232,339,440]
    for i,n in enumerate(("eye","eyelid","ear","nose","lips","mouth","braid","ornament")):
        j=i%4;y0,y1=(763,864) if i<4 else (895,988)
        q["detail_"+n]=(e[j]+2,y0,e[j+1]-2,y1)
    return q
def montage(items,name):
    w=220; h=250; cols=6
    out=Image.new("RGB",(w*cols,h*max(1,(len(items)+cols-1)//cols)),(31,31,34));d=ImageDraw.Draw(out)
    for i,(label,im,status) in enumerate(items):
        x=i%cols*w;y=i//cols*h
        p=ImageOps.contain(im.convert("RGB"),(w-12,h-38))
        out.paste(p,(x+(w-p.width)//2,y+4))
        c={"FAIL":"#ff6464","REVIEW_ONLY":"#ffcb65","OK":"#84e49b"}[status]
        d.rectangle((x+1,y+1,x+w-2,y+h-2),outline=c,width=3)
        d.text((x+5,y+h-32),label,fill="white");d.text((x+5,y+h-17),status,fill=c)
    out.save(O/name,quality=93)
def foreground(im):
    a=np.asarray(im.convert("RGB"),dtype=float)
    # Proxy only: color distance from dominant dark/neutral border.
    b=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]],axis=0)
    bg=np.median(b,axis=0)
    m=np.linalg.norm(a-bg,axis=2)>36
    lab,k=ndi.label(m);counts=np.bincount(lab.ravel());counts[0]=0
    if k:
        keep=np.flatnonzero(counts>=max(9,m.size*.0005));keep=keep[keep!=0];m=np.isin(lab,keep)
    return m
R={"revision":"P388","input_image":str(S),"cells":{},"fail_reasons":[],"review_reasons":[],"semantic_checks":{"status":"UNVERIFIED","note":"Pixel proxies cannot certify angles, hair-only semantics, hidden geometry or identity."}}
items=[]; masks=[]; adapter_path=None
def fail(s):R["fail_reasons"].append(s)
def review(s):R["review_reasons"].append(s)
try:
    if not S.is_file():raise ValueError("Missing integrated original")
    im=Image.open(S).convert("RGB");W,H=im.size
    R.update(source_size=[W,H],source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),cell_count_expected=48)
    q=boxes()
    # V2 preserves exact legacy 1536x1024 top coordinates; append 6 and 8 cells.
    # All content must fit inside the cell, no labels or borders in the crop.
    ratio=W/H
    if W*1664==H*1536:
        R["format"]="V2_48"
        for i,n in enumerate(N):q["H_"+n]=(i*256+4,1032,(i+1)*256-4,1344)
        for i,n in enumerate(P):q["P_"+n]=(i*192+4,1360,(i+1)*192-4,1656)
        base_h=1664
    elif abs(ratio-1.5)<.015:
        R["format"]="legacy_34";base_h=1024
        fail("Dedicated hair-only 6 views and 8 additional slots absent from legacy input")
    else:
        R["format"]="unknown";base_h=1024
        fail("Unknown layout: expected exact legacy or extended fixed grid; no guessed split")
        q={}
    R["cell_count_detected"]=len(q)
    cropdir=O/"native";cropdir.mkdir(exist_ok=True)
    for n,b in q.items():
        c=(round(b[0]*W/1536),round(b[1]*H/base_h),round(b[2]*W/1536),round(b[3]*H/base_h))
        p=im.crop(c);p.save(cropdir/(n+".png"))
        m=foreground(p);a=np.asarray(p)
        problems=[];warnings=[]
        if min(p.size)<512:problems.append("native short side <512")
        elif min(p.size)<1024:warnings.append("native short side <1024")
        if a.std(axis=(0,1)).max()<5 or m.mean()<.005:problems.append("empty or no measurable foreground")
        # For hair-only slots, examine a 2% edge strip and retain the full mask.
        # Edge contact is a clipping risk proxy, not measured missing area.
        k=max(1,round(min(p.size)*.02))
        edge=np.zeros(m.shape,bool);edge[:k]=True;edge[-k:]=True;edge[:,:k]=True;edge[:,-k:]=True
        edge_fraction=float((m&edge).sum()/max(1,m.sum()))
        edge_contact=bool(m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any())
        if n.startswith(("H_","P_")):
            if edge_fraction>=.15:problems.append("foreground edge-risk proxy >=15%")
            elif edge_fraction>=.05 or edge_contact:warnings.append("foreground touches crop boundary; inspect clipping")
        status="FAIL" if problems else "REVIEW_ONLY" if warnings else "OK"
        R["cells"][n]={"box":c,"native_size":list(p.size),"foreground_fraction":float(m.mean()),"edge_foreground_fraction_proxy":edge_fraction,"edge_contact":edge_contact,"status":status,"fail":problems,"warnings":warnings}
        for t in problems:fail(n+": "+t)
        for t in warnings:review(n+": "+t)
        overlay=np.array(p);overlay[m&edge]=[255,45,45]
        items.append((n,Image.fromarray(overlay),status));masks.append((n,Image.fromarray(np.uint8(m)*255),status))
    if R.get("format")=="V2_48":
        # Detect near-identical views, including mirror duplicates; no claim of pose classification.
        names=["H_"+n for n in N]
        for i,n in enumerate(names):
            a=np.asarray(Image.open(cropdir/(n+".png")).convert("L").resize((64,64)),float)/255
            for j in range(i):
                m=names[j];b=np.asarray(Image.open(cropdir/(m+".png")).convert("L").resize((64,64)),float)/255
                if np.mean(np.abs(a-b))<.015:fail(n+" duplicates "+m)
        if not R["fail_reasons"]:
            from p388_adapter import make_adapter
            adapter_path,record=make_adapter(im,boxes(),cropdir,O)
            R["adapter"]=record
            review("Angle, identity and semantic part geometry are unverified. Six dedicated references registered; eight part panels are not yet registered as per-view masks. Diagnostic Blender only.")
        else:
            R["adapter"]={"status":"SKIPPED","reason":"input pixel gate failed"}
    R["format_ok"]=R.get("format")=="V2_48" and len(q)==48
except Exception as e:
    fail(type(e).__name__+": "+str(e));R["exception"]=traceback.format_exc()
finally:
    status="FAIL" if R["fail_reasons"] else "REVIEW_ONLY" if R["review_reasons"] else "OK"
    R.update(overall_status=status,review_only=status=="REVIEW_ONLY",releaseApproved=False)
    (O/"preflight_report.json").write_text(json.dumps(R,indent=2,ensure_ascii=False))
    (O/"audit.json").write_text(json.dumps({"revision":"P388","preflight":R,"releaseApproved":False,"blender_started":False},indent=2))
    (O/"preflight_fail_reasons.txt").write_text("\n".join(R["fail_reasons"]+R["review_reasons"])+"\n")
    if not items:
        items=[("INPUT UNAVAILABLE",Image.new("RGB",(200,200),(45,45,45)),"FAIL")]
    montage(items,"preflight_review.jpg");montage(masks or items,"preflight_mask_review.jpg")
    print(status, len(R["fail_reasons"]), "fail reasons")
if status!="FAIL" and adapter_path is not None:
    env=os.environ.get("GITHUB_ENV")
    if env:
        with open(env,"a") as f:
            f.write("ORIGINAL_FACE_SHEET="+str(S)+"\nFACE_SHEET="+str(adapter_path)+"\nPREFLIGHT_STATUS="+status+"\n")
    sys.exit(0)
sys.exit(1)
