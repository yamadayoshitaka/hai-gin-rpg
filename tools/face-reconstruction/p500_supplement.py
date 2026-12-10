"""P500 supplemental reference crop importer for the fixed three-sheet contract.
A supplement is a transport sheet, not a fourth model input group.
Never equate generated transparency with verified segmentation or identity.
"""
import argparse,hashlib,json,re,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps,ImageChops
import numpy as np
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,d):
    q=p.with_suffix(".tmp");q.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n");q.replace(p)
def expected(t):
    return {s+"/"+c["id"]:c for s,v in t["sheets"].items() for c in v["slots"]}
def check_manifest(root,m,t):
    assert m["schema"]=="p499-native-candidates-v1"
    assert re.fullmatch(r"[A-Za-z0-9_-]+",m["character"])
    assert re.fullmatch(r"[0-9a-f]{64}",m["identity_sha256"])
    ex=expected(t);assert set(m["slots"])<=set(ex),"unknown slot"
    for key,r in m["slots"].items():
        p=root/r["path"]
        assert p.resolve().is_relative_to(root.resolve()) and p.is_file() and sha(p)==r["sha256"],"candidate checksum failure: "+key
        with Image.open(p) as im:assert list(im.size)==r["native_size"]
    return ex
def merge(root,source,layout,t,replace=False):
    p=root/"candidate_manifest.json";m=load(p);ex=check_manifest(root,m,t)
    assert layout["character"]==m["character"] and layout["identity_sha256"]==m["identity_sha256"],"identity mismatch"
    assert sha(source)==layout["source_sha256"],"supplement hash mismatch"
    img=Image.open(source).convert("RGBA");w,h=img.size
    assert layout["source_size"]==[w,h],"source dimensions mismatch"
    specs=layout["slots"]
    assert specs and len({r["id"] for r in specs})==len(specs)
    boxes=[]
    for spec in specs:
        key=spec["id"];assert key in ex
        x0,y0,x1,y1=spec["box"];assert 0<=x0<x1<=w and 0<=y0<y1<=h and min(x1-x0,y1-y0)>=64
        for a,b,c,d in boxes:assert max(x0,a)>=min(x1,c) or max(y0,b)>=min(y1,d),"overlapping crop boxes"
        boxes.append(spec["box"])
        prior=m["slots"].get(key)
        if prior:
            assert replace and not prior.get("semantic_approved"),"refusing existing or approved slot: "+key
    digest=sha(source);dest=root/"sources"/(digest+".png");dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copyfile(source,dest)
    assert sha(dest)==digest
    review=[]
    for spec in specs:
        key=spec["id"];prior=m["slots"].get(key)
        crop=img.crop(tuple(spec["box"]));raw=np.asarray(crop).copy()
        # Preserve supplied alpha and RGB exactly. It is not a verified
        # mask; if opaque, P499 attempts alpha extraction as usual.
        rgb=crop.convert("RGB")
        stem=Path(key)
        dst=root/"slots"/stem.parent/(stem.name+"_"+digest[:12]+".png")
        rp=root/"native_rgb"/stem.parent/(stem.name+"_"+digest[:12]+".png")
        for f in (dst,rp):f.parent.mkdir(parents=True,exist_ok=True)
        crop.save(dst);rgb.save(rp)
        with Image.open(dst) as a:assert ImageChops.difference(a.convert("RGB"),rgb).getbbox() is None
        edge=np.concatenate([raw[0,:,3],raw[-1,:,3],raw[:,0,3],raw[:,-1,3]])
        notes=list(spec.get("review_notes",[]))
        if float((edge>=128).mean())>.10:notes.append("foreground near crop border; inspect clipping")
        rec={"path":dst.relative_to(root).as_posix(),"sha256":sha(dst),"native_size":list(crop.size),"kind":spec.get("kind","silhouette"),"source_file":source.name,"source_path":dest.relative_to(root).as_posix(),"source_sha256":digest,"crop_box":spec["box"],"alpha_method":"generated_alpha_candidate" if raw[:,:,3].min()<255 else "opaque_candidate","native_rgb_path":rp.relative_to(root).as_posix(),"native_rgb_sha256":sha(rp),"semantic_approved":False,"identity_verified":False,"review_notes":notes}
        if prior:rec["previous_candidate"]=prior
        m["slots"][key]=rec;review.append((key,crop,notes))
    m["missing_slots"]=sorted(set(ex)-set(m["slots"]))
    m["semantic_unapproved_slots"]=sorted(k for k,r in m["slots"].items() if not r.get("semantic_approved"))
    m["candidate_complete"]=not m["missing_slots"];m["geometry_ready"]=False
    m["note"]="P500 supplemental candidates merged; full slot count is not semantic approval or geometry readiness"
    write(p,m)
    cw,ch=300,460;sheet=Image.new("RGB",(cw*len(review),ch),(35,39,45));dr=ImageDraw.Draw(sheet)
    for i,(key,crop,notes) in enumerate(review):
        thumb=ImageOps.contain(crop,(cw-12,ch-56));bg=Image.new("RGBA",thumb.size,(65,70,78,255));bg.alpha_composite(thumb)
        sheet.paste(bg.convert("RGB"),(i*cw+(cw-thumb.width)//2,22));dr.text((i*cw+6,5),key,fill="white");dr.text((i*cw+6,ch-28),"CANDIDATE / REVIEW",fill=(255,185,100))
    sheet.save(root/"supplement_review.jpg",quality=94)
    print("P500_SUPPLEMENT",len(review),"candidate_count",len(m["slots"]),"missing",len(m["missing_slots"]),"semantic_unapproved",len(m["semantic_unapproved_slots"]),flush=True)
    return m
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--source",type=Path,required=True);p.add_argument("--layout",type=Path,required=True);p.add_argument("--replace-unapproved",action="store_true");a=p.parse_args()
    merge(a.root,a.source,load(a.layout),load(T),a.replace_unapproved)
if __name__=="__main__":main()
