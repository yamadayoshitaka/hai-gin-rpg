"""Persistent per-character three-sheet registry. No generated replacements.
Commands stage/replace/approve/absent are deliberate input operations.
Gate never promotes a candidate, including upscaled or unreviewed images.
"""
import argparse,hashlib,json,math,re,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps,ImageStat
ROOT=Path("assets/face-jobs")
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix(p.suffix+".tmp");q.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n");q.replace(p)
def load(p):return json.loads(p.read_text())
def ctx(character):
    assert re.fullmatch(r"[A-Za-z0-9_-]+",character),"invalid character"
    from p498_generation_requests import resolve
    profile,identity=resolve(character)
    assert profile["id"]==character,"use canonical character id for registration"
    identity_hash=sha(identity)
    t=load(T);root=ROOT/character/"three-sheet-v1";reg=root/"registry.json"
    d=load(reg) if reg.exists() else {"schema":t["schema"],"character":character,"template_sha256":sha(T),"identity_sha256":identity_hash,"slots":{},"sheets":{}}
    assert d["template_sha256"]==sha(T) and d["character"]==character and d.get("identity_sha256")==identity_hash,"template or identity mismatch; explicit migration/review required"
    slots={sheet+"/"+s["id"]:s for sheet,v in t["sheets"].items() for s in v["slots"]}
    return t,root,reg,d,slots
def imagecheck(p,t):
    with Image.open(p) as im:
        im.load();sz=list(im.size);variance=max(ImageStat.Stat(im.convert("RGB")).stddev)
    return sz,["native_short_edge_below_minimum"]*(min(sz)<t["minimum_native_short_edge"])+["blank_or_low_variance"]*(variance<5)
def store(root,src):
    h=sha(src);dest=root/"sources"/(h+src.suffix.lower());dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copyfile(src,dest)
    assert sha(dest)==h
    return dest
def candidate(root,key,dest,source,origin,box,t,prior):
    size,issues=imagecheck(dest,t)
    return {"state":"candidate","path":dest.relative_to(root).as_posix(),"sha256":sha(dest),"source":source.relative_to(root).as_posix(),"source_sha256":sha(source),"origin":origin,"crop_box":box,"native_size":size,"issues":issues,"previous_approved_sha256":prior.get("sha256") if prior.get("state")=="approved" else None}
def stage(character,sheet,src):
    t,root,reg,d,slots=ctx(character);assert sheet in t["sheets"]
    source=store(root,src)
    with Image.open(source) as im:
        im=im.convert("RGB");w,h=im.size
        for key,s in slots.items():
            if not key.startswith(sheet+"/"):continue
            prior=d["slots"].get(key,{})
            if prior.get("state") in ("approved","absent"):continue
            box=[round(v*q) for v,q in zip(s["box"],(w,h,w,h))]
            dest=root/"candidates"/key/(sha(source)+".png");dest.parent.mkdir(parents=True,exist_ok=True)
            im.crop(tuple(box)).save(dest)
            d["slots"][key]=candidate(root,key,dest,source,"exact_sheet_crop",box,t,prior)
    d["sheets"][sheet]={"source":source.relative_to(root).as_posix(),"sha256":sha(source),"native_size":[w,h]}
    write(reg,d)
def replace(character,key,src):
    t,root,reg,d,slots=ctx(character);assert key in slots
    prior=d["slots"].get(key,{})
    source=store(root,src);dest=root/"candidates"/key/(sha(source)+".png");dest.parent.mkdir(parents=True,exist_ok=True)
    with Image.open(source) as im:im.convert("RGB").save(dest)
    rec=candidate(root,key,dest,source,"native_replacement",None,t,prior)
    # An explicit replacement does not destroy the accepted crop; the
    # previous accepted image remains saved in the content-addressed folder.
    d["slots"][key]=rec;write(reg,d)
def validate(root,rec,t):
    p=root/rec["path"];src=root/rec["source"]
    assert p.is_file() and src.is_file(),"file missing"
    assert sha(p)==rec["sha256"] and sha(src)==rec["source_sha256"],"hash mismatch"
    sz,issues=imagecheck(p,t)
    assert not issues and sz==rec["native_size"],str(issues)
    with Image.open(p) as im,Image.open(src) as parent:
        from PIL import ImageChops
        if rec["origin"]=="exact_sheet_crop":
            x0,y0,x1,y1=rec["crop_box"];assert 0<=x0<x1<=parent.width and 0<=y0<y1<=parent.height
            original=parent.crop((x0,y0,x1,y1)).convert("RGB")
        elif rec["origin"]=="native_replacement":original=parent.convert("RGB")
        else:raise ValueError("unknown origin")
        assert original.size==im.size and ImageChops.difference(original,im.convert("RGB")).getbbox() is None,"not native pixels"
def approve(character,key,reviewer):
    t,root,reg,d,slots=ctx(character);assert key in slots and reviewer.strip()
    r=d["slots"][key];assert r["state"]=="candidate"
    validate(root,r,t)
    src=root/r["path"];dst=root/"accepted"/key/(r["sha256"]+".png");dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    r.update({"state":"approved","path":dst.relative_to(root).as_posix(),"review":{"reviewer":reviewer,"identity":True,"view_pose":True,"no_clipping":True,"part_content":True,"native_provenance":True}})
    write(reg,d)
def absent(character,key,reviewer,reason):
    t,root,reg,d,slots=ctx(character);assert slots[key]["allow_absent"] and reviewer.strip() and reason.strip()
    d["slots"][key]={"state":"absent","reviewer":reviewer,"reason":reason};write(reg,d)
def gate(character,out):
    t,root,reg,d,slots=ctx(character);out.mkdir(parents=True,exist_ok=True)
    rows={};accepted={};seen={}
    for key,s in slots.items():
        rec=d["slots"].get(key,{});state=rec.get("state","missing");reasons=[]
        if state=="absent":
            if not s["allow_absent"] or not rec.get("reviewer") or not rec.get("reason"):reasons.append("absence_not_approved")
        elif state!="approved":reasons=[state]+rec.get("issues",[])
        else:
            try:
                validate(root,rec,t)
                rev=rec["review"];assert rev["reviewer"] and all(rev[k] is True for k in ("identity","view_pose","no_clipping","part_content","native_provenance"))
                if rec["sha256"] in seen:raise ValueError("duplicate slot image: "+seen[rec["sha256"]])
                seen[rec["sha256"]]=key
            except (KeyError,ValueError,OSError,AssertionError) as e:reasons.append(str(e) or "invalid approval")
        rows[key]={"state":state,"ready":not reasons,"reasons":reasons,"native_size":rec.get("native_size"),"sha256":rec.get("sha256")}
        if not reasons:accepted[key]=rec
    all_ready=all(v["ready"] for v in rows.values())
    # Review sheet displays actual crops, never invented source pictures.
    keys=list(slots);cw,ch=200,228;cols=6
    canvas=Image.new("RGB",(cols*cw,math.ceil(len(keys)/cols)*ch),(32,35,41));draw=ImageDraw.Draw(canvas)
    for i,key in enumerate(keys):
        x=i%cols*cw;y=i//cols*ch;rec=d["slots"].get(key,{})
        if rec.get("path") and (root/rec["path"]).is_file():
            with Image.open(root/rec["path"]) as im:
                im=ImageOps.contain(im.convert("RGB"),(cw-10,ch-45));canvas.paste(im,(x+(cw-im.width)//2,y+4))
        draw.text((x+4,y+ch-38),key,fill="white");draw.text((x+4,y+ch-21),rows[key]["state"],fill=(110,220,150) if rows[key]["ready"] else (240,160,90))
    canvas.save(out/"registration_review.jpg",quality=90)
    report={"character":character,"schema":t["schema"],"template_sha256":sha(T),"identity_sha256":d["identity_sha256"],"ready":all_ready,"status":"READY_FOR_GEOMETRY" if all_ready else "WAITING_FOR_INPUTS","total":len(rows),"ready_count":sum(r["ready"] for r in rows.values()),"slots":rows,"geometry_started":False,"releaseApproved":False}
    write(out/"intake_report.json",report)
    if all_ready:write(out/"accepted_input_manifest.json",{"character":character,"root":str(root),"template_sha256":sha(T),"identity_sha256":d["identity_sha256"],"slots":accepted})
    else:(out/"accepted_input_manifest.json").unlink(missing_ok=True)
    print(json.dumps({k:v for k,v in report.items() if k!="slots"}))
    return all_ready
def main():
    p=argparse.ArgumentParser();p.add_argument("character");sp=p.add_subparsers(dest="cmd",required=True)
    a=sp.add_parser("stage");a.add_argument("sheet");a.add_argument("image",type=Path)
    a=sp.add_parser("replace");a.add_argument("slot");a.add_argument("image",type=Path)
    a=sp.add_parser("approve");a.add_argument("slot");a.add_argument("--reviewer",required=True)
    a=sp.add_parser("absent");a.add_argument("slot");a.add_argument("--reviewer",required=True);a.add_argument("--reason",required=True)
    a=sp.add_parser("gate");a.add_argument("--out",type=Path,required=True)
    a=p.parse_args();c=a.character
    if a.cmd=="stage":stage(c,a.sheet,a.image)
    elif a.cmd=="replace":replace(c,a.slot,a.image)
    elif a.cmd=="approve":approve(c,a.slot,a.reviewer)
    elif a.cmd=="absent":absent(c,a.slot,a.reviewer,a.reason)
    elif a.cmd=="gate":gate(c,a.out)
if __name__=="__main__":main()
