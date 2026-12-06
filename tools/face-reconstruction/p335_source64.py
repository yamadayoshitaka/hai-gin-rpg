#!/usr/bin/env python3
"""P335 SOURCE64 prompt assembly and source intake. No model production claim."""
import argparse, hashlib, json, re
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageStat
ROOT=Path(__file__).resolve().parents[2]
T=ROOT/"tools/face-reconstruction/templates/source64"
M=json.loads((T/"manifest.json").read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def profile(cid):
    if not re.fullmatch(r"[a-z0-9_-]+",cid):raise ValueError("invalid character ID")
    p=json.loads((ROOT/M["profile_dir"]/(cid+"_profile.json")).read_text())
    if p["id"]!=cid:raise ValueError("profile identity mismatch")
    src=p.get("identity_source")
    if not src:raise ValueError("registered identity source missing")
    q=ROOT/src["path"]
    if not q.is_file():raise ValueError("identity source file missing")
    if src.get("git_blob"):
        b=q.read_bytes();actual=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
        if actual!=src["git_blob"]:raise ValueError("identity source blob mismatch")
    return p,q
def make_prompts(cid,mode,out):
    p,q=profile(cid);l=M["layouts"][mode];out.mkdir(parents=True,exist_ok=True)
    for i,n in enumerate(l["files"]):
        cells=M["cells"][i*l["cells_per_file"]:(i+1)*l["cells_per_file"]]
        s=(T/"PROMPT_TEMPLATE.md").read_text()
        for key,value in {"CHARACTER_PROFILE_JSON":json.dumps(p,ensure_ascii=False),"PAGE_NAME":n,"COLS":str(l["cols"]),"ROWS":str(l["rows"]),"CELL_LIST":", ".join(cells)}.items():s=s.replace("{{"+key+"}}",value)
        (out/(Path(n).stem+".md")).write_text(s)
    print("identity reference:",q,"sha256:",sha(q))
def validate(cid,out):
    p,q=profile(cid);root=ROOT/M["output_dir"].format(character_id=cid)
    out.mkdir(parents=True,exist_ok=True)
    audit={"character":cid,"template":"P335/source64","format_pass":False,"content_verified":False,"generation_allowed":False,"production_started":False}
    try:
        ready=json.loads((root/"ready.json").read_text())
        if ready["character_id"]!=cid or ready["template_id"]!="source64":raise ValueError("ready identity mismatch")
        if ready["identity_sha256"]!=sha(q):raise ValueError("identity source hash mismatch")
        if ready.get("generator")!="ChatGPT Images":raise ValueError("unexpected generation provenance")
        l=M["layouts"][ready["layout"]];records=ready["pages"]
        if ready["layout"]=="individual_cells" and ready.get("cell_mapping_reviewed") is not True:raise ValueError("individual cell mapping must be explicitly reviewed")
        if set(records)!=set(l["files"]):raise ValueError("missing or unexpected page")
        native=out/"native";native.mkdir(exist_ok=True)
        seen={};cells=[];review=Image.new("RGB",(8*180,8*202),(32,32,36));d=ImageDraw.Draw(review)
        for i,n in enumerate(l["files"]):
            path=root/n
            if sha(path)!=records[n]:raise ValueError("page SHA256 mismatch: "+n)
            with Image.open(path) as im:
                if im.format!="PNG":raise ValueError("not PNG: "+n)
                im.load();im=im.convert("RGB")
                w,h=im.size;cols,rows=l["cols"],l["rows"]
                if w%cols or h%rows:raise ValueError("nonintegral cell grid: "+n)
                cw,ch=w//cols,h//rows
                if cw!=ch or min(cw,ch)<M["native_min_cell_px"]:raise ValueError("native cell resolution/layout below minimum: "+n)
                for j in range(l["cells_per_file"]):
                    k=i*l["cells_per_file"]+j;name=M["cells"][k];x=j%cols*cw;y=j//cols*ch
                    crop=im.crop((x,y,x+cw,y+ch));digest=hashlib.sha256(crop.tobytes()).hexdigest()
                    if max(ImageStat.Stat(crop).stddev)<3:raise ValueError("blank cell: "+name)
                    if digest in seen:raise ValueError("duplicate cells: "+seen[digest]+"/"+name)
                    seen[digest]=name;crop.save(native/(name+".png"))
                    cells.append({"name":name,"page":n,"box":[x,y,x+cw,y+ch],"native_size":[cw,ch],"pixel_sha256":digest})
                    rx=k%8*180;ry=k//8*202;review.paste(ImageOps.contain(crop,(170,170)),(rx+5,ry+4));d.text((rx+4,ry+176),name,fill="white")
        if len(cells)!=64:raise ValueError("cell count mismatch")
        review.save(out/"source64_review.jpg",quality=94)
        audit.update(format_pass=True,cells=cells,identity_sha256=sha(q),layout=ready["layout"],status="format_only_content_and_blender_adapter_pending")
    except Exception as e:
        audit.update(error=str(e));raise
    finally:(out/"intake_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
def self_test():
    assert len(M["cells"])==len(set(M["cells"]))==64
    for l in M["layouts"].values():assert len(l["files"])*l["cells_per_file"]==64 and l["cols"]*l["rows"]==l["cells_per_file"]
    for cid in ("lucia","shion"):profile(cid)
    print("P335 schema and two registered identity references verified; no actual production")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=["prompts","validate","self-test"]);ap.add_argument("--character",default="lucia");ap.add_argument("--layout",choices=list(M["layouts"]),default="two_sheets");ap.add_argument("--out",type=Path,default=Path("work/p335"));a=ap.parse_args()
    if a.mode=="prompts":make_prompts(a.character,a.layout,a.out)
    elif a.mode=="validate":validate(a.character,a.out)
    else:self_test()
