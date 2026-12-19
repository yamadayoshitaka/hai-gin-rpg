"""P251 execution controller, without changing the registered scheme.
Adapters must implement actual image production, content review and reconstruction.
Missing adapters, materials or evidence never imply completion.
"""
import argparse, hashlib, json, shlex, subprocess, sys
from pathlib import Path
from PIL import Image
from p243_image_intake import SPECS, MIN_CELL, load, intake
CAST=("commander-male","lucia","iris","shion","garan")
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding="utf-8")
def blob(p):
    b=p.read_bytes()
    return hashlib.sha1(("blob %d\0"%len(b)).encode()+b).hexdigest()
def templates(repo):
    root=repo/"tools/face-reconstruction/templates/commander-female"
    manifest=json.loads((root/"manifest.json").read_text())
    out={}
    for f in manifest["files"]:
        p=root/f["name"]
        if p.stat().st_size!=f["bytes"] or blob(p)!=f["git_blob_sha"]:
            raise ValueError("Fixed template hash mismatch: "+str(p))
        out[p.stem]={"path":str(p),"sha256":digest(p)}
    if set(out)!=set(list(SPECS)[:6]):raise ValueError("Fixed template set mismatch")
    return out
def inspect_group(src,group,spec):
    cols,rows,names=spec
    sheet=src/(group+".png"); folder=src/group
    good={}; bad={}
    try:
        if sheet.exists():
            if folder.exists():raise ValueError("Ambiguous sheet and individual files")
            im=load(sheet); w,h=im.size
            if w%cols or h%rows or w//cols!=h//rows:raise ValueError("Invalid grid")
            s=w//cols
            images=[im.crop((i%cols*s,i//cols*s,(i%cols+1)*s,(i//cols+1)*s)) for i in range(len(names))]
        else:
            images=[]
            for n in names:
                try:images.append(load(folder/(n+".png")))
                except Exception as e:images.append(e)
    except Exception as e:return {},{n:str(e) for n in names}
    seen=set()
    for n,im in zip(names,images):
        try:
            if isinstance(im,Exception):raise im
            if im.width!=im.height or im.width<MIN_CELL:raise ValueError("Cell below native square 512px")
            if max(hi-lo for lo,hi in im.getextrema())<12:raise ValueError("Empty cell")
            h=hashlib.sha256(im.tobytes()).hexdigest()
            if h in seen:raise ValueError("Duplicate cell")
            seen.add(h);good[n]={"rgb_sha256":h,"size":im.width}
        except Exception as e:bad[n]=str(e)
    return good,bad
def invoke(command,request,result):
    if not command:raise RuntimeError("Required adapter not configured")
    if result.exists():result.unlink()
    subprocess.run(shlex.split(command)+[str(request),str(result)],check=True,timeout=7200)
    return json.loads(result.read_text())
def run(a):
    repo=a.repo.resolve(); src=a.inputs.resolve(); out=a.output.resolve()
    if src==out or src in out.parents or out in src.parents:raise ValueError("Separate source and output directories required")
    if out.exists() and any(out.iterdir()):raise ValueError("Use a fresh output directory; existing source inputs persist")
    out.mkdir(parents=True,exist_ok=True)
    fixed=templates(repo)
    refs=json.loads(a.references.read_text()) if a.references else {}
    report={"schema":"P251-controller-v1","fixed_templates":fixed,"characters":{},"releaseApproved":False}
    for cid in CAST:
        c=src/cid; c.mkdir(parents=True,exist_ok=True); d=out/cid;d.mkdir()
        rec={"state":"MATERIALS_PENDING","format_cells":0,"required":84,"generation_allowed":False,"releaseApproved":False,"groups":{}}
        report["characters"][cid]=rec
        ref=refs.get(cid)
        if ref:
            p=Path(ref["path"]).resolve()
            if not p.is_file() or digest(p)!=ref["sha256"]:ref=None
            else:ref={**ref,"path":str(p)}
        for g,spec in SPECS.items():
            good,bad=inspect_group(c,g,spec)
            if bad:
                req={"character":cid,"group":g,"layout_reference":fixed.get(g),"identity_reference":ref,
                     "missing_or_invalid":bad,"existing_valid":good,"grid":list(spec[:2]),"cell_order":spec[2],
                     "min_native_px":MIN_CELL,"input_dir":str(c),"instruction":"Use actual fixed layout image A and approved identity image B. One person only. Preserve valid cells. No donor mesh. Additional sets follow IMAGE_TEMPLATE.md."}
                q=d/(g+"-request.json");save(q,req)
                if a.images and ref:
                    try:invoke(a.images,q,d/(g+"-adapter.json"))
                    except Exception as e:rec.setdefault("adapter_errors",{})[g]=str(e)
                    good,bad=inspect_group(c,g,spec)
            rec["groups"][g]={"valid":good,"invalid":bad}
            rec["format_cells"]+=len(good)
        if rec["format_cells"]!=84:continue
        try:
            m=intake(c,d/"intake")
            p=d/"intake/intake.json"
            rec["intake_sha256"]=digest(p)
            rec["state"]="CONTENT_REVIEW_REQUIRED"
            if not ref or not a.review:continue
            req=d/"review-request.json";save(req,{"character":cid,"identity_reference":ref,"intake":str(p),"intake_sha256":digest(p),"checks":["identity","camera_calibration","pose_expression","anatomy","hair_consistency"]})
            result=invoke(a.review,req,d/"content-review.json")
            if result.get("character")!=cid or result.get("intake_sha256")!=digest(p) or not all(result.get("checks",{}).get(k) is True for k in ["identity","camera_calibration","pose_expression","anatomy","hair_consistency"]):
                rec["state"]="CONTENT_REJECTED";continue
            rec["state"]="BLENDER_ADAPTER_REQUIRED"
            if not a.blender:continue
            request=d/"build-request.json"; save(request,{"character":cid,"intake":str(p),"content_review":str(d/"content-review.json"),"output_dir":str(d/"build"),"scheme":str(repo/"tools/face-reconstruction/SKILL.md"),"releaseApproved":False})
            result=invoke(a.blender,request,d/"build-result.json")
            build=d/"build"; glb=build/(cid+"_REVIEW.glb")
            required=[glb,build/(cid+".blend"),build/"audit.json",build/"review.jpg",build/"restore.zip"]
            if not all(p.is_file() and p.stat().st_size>0 for p in required):raise ValueError("Missing real build output")
            import struct
            with glb.open("rb") as f:
                magic,version,length=struct.unpack("<4sII",f.read(12))
                if magic!=b"glTF" or version!=2 or length!=glb.stat().st_size:raise ValueError("Invalid GLB header")
            rec["state"]="REVIEW_OUTPUT_PRESENT_UNVERIFIED"
            rec["outputs"]={p.name:digest(p) for p in required}
            # Never auto-release: actual geometric and animation regression verification is separate.
        except Exception as e:
            rec["state"]="REJECTED";rec["error"]=str(e)
    save(out/"batch-status.json",report)
    print(json.dumps({cid:{"state":r["state"],"format_cells":r["format_cells"]} for cid,r in report["characters"].items()},ensure_ascii=False))
    return 2
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument("--inputs",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--references",type=Path,help="JSON of approved per-character identity paths and SHA256")
    p.add_argument("--images",help="Image adapter executable plus optional arguments")
    p.add_argument("--review",help="Content review adapter executable plus optional arguments")
    p.add_argument("--blender",help="Blender reconstruction adapter executable plus optional arguments")
    return run(p.parse_args())
if __name__=="__main__":sys.exit(main())
