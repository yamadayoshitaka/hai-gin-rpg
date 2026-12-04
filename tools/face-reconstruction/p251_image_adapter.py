"""P251 image exchange adapter: offline inbox or explicitly enabled paid Image API.
The two paths consume the controller's request JSON and produce a receipt.
Only native-size PNG cells are imported; no semantic approval is inferred.
"""
import argparse, base64, hashlib, io, json, os, sys, tempfile
from pathlib import Path
from PIL import Image
from p243_image_intake import SPECS, MIN_CELL, load
from p251_batch_controller import CAST, inspect_group, digest, save

def verified(ref):
    if not ref:raise ValueError("Missing actual reference image")
    p=Path(ref["path"])
    if not p.is_file() or digest(p)!=ref["sha256"]:raise ValueError("Reference hash mismatch")
    with Image.open(p) as im:
        if im.format not in ("PNG","WEBP","JPEG"):raise ValueError("Unsupported reference format")
        im.verify()
    return p

def request_check(q):
    cid,g=q["character"],q["group"]
    if cid not in CAST or g not in SPECS:raise ValueError("Unknown character/group")
    cols,rows,names=SPECS[g]
    if list(q["grid"])!=[cols,rows] or list(q["cell_order"])!=names:raise ValueError("Grid/order mismatch")
    if q["min_native_px"]!=MIN_CELL:raise ValueError("Resolution gate changed")
    src=Path(q["input_dir"]).resolve()
    if src.name!=cid:raise ValueError("Character directory mismatch")
    actual_good,actual_bad=inspect_group(src,g,SPECS[g])
    if actual_good!=q["existing_valid"] or set(actual_bad)!=set(q["missing_or_invalid"]):raise ValueError("Stale request; rerun controller")
    return src,g,actual_good,actual_bad

def import_sheet(q,p):
    src,g,good,bad=request_check(q)
    if not bad:return {"imported":[],"state":"ALREADY_PRESENT"}
    cols,rows,names=SPECS[g];im=load(p);w,h=im.size
    if w%cols or h%rows or w//cols!=h//rows or w//cols<MIN_CELL:raise ValueError("Candidate violates native square cell size")
    s=w//cols;tiles={n:im.crop((i%cols*s,i//cols*s,(i%cols+1)*s,(i//cols+1)*s)) for i,n in enumerate(names)}
    seen={v["rgb_sha256"] for v in good.values()}
    for n in bad:
        t=tiles[n];h=hashlib.sha256(t.tobytes()).hexdigest()
        if max(b-a for a,b in t.getextrema())<12 or h in seen:raise ValueError("Empty or duplicate candidate "+n)
        seen.add(h)
    target=src/(g+".png")
    if target.exists():
        # Never overwrite a partially accepted source sheet. Normalize it separately,
        # with a backup, before requesting individual missing cells.
        raise ValueError("Existing sheet must be archived and normalized before replacement; no data changed")
    folder=src/g;folder.mkdir(parents=True,exist_ok=True)
    for n in bad:
        dest=folder/(n+".png")
        with tempfile.NamedTemporaryFile(dir=folder,suffix=".png",delete=False) as f:tmp=Path(f.name)
        try:
            tiles[n].save(tmp,format="PNG")
            os.replace(tmp,dest)
        finally:tmp.unlink(missing_ok=True)
    valid,invalid=inspect_group(src,g,SPECS[g])
    if invalid:raise ValueError("Imported group still invalid")
    return {"state":"FORMAT_ONLY","imported":list(bad),"candidate_sha256":digest(p),"format_cells":len(valid),"identity_verified":False,"generation_allowed":False}

def api_sheet(q,layout,identity,ledger,max_calls):
    if os.environ.get("P251_ALLOW_PAID_IMAGE_API")!="YES":raise RuntimeError("Paid API not explicitly enabled")
    if not os.environ.get("OPENAI_API_KEY"):raise RuntimeError("OPENAI_API_KEY not configured")
    if not layout:raise ValueError("No actual layout reference for this set; supply supplemental reference")
    if not 1<=max_calls<=50:raise ValueError("Explicit call budget 1..50 required")
    # Reserve attempts before sending, including failures. No automatic retries.
    import fcntl
    ledger.parent.mkdir(parents=True,exist_ok=True)
    with ledger.open("a+",encoding="utf-8") as f:
        fcntl.flock(f,fcntl.LOCK_EX);f.seek(0)
        count=sum(1 for line in f if line.strip())
        if count>=max_calls:raise RuntimeError("Paid API call budget exhausted")
        f.write(json.dumps({"character":q["character"],"group":q["group"]})+"\n");f.flush();os.fsync(f.fileno())
    import requests
    cols,rows=q["grid"]
    size=f"{cols*512}x{rows*512}"
    spec=Path(__file__).with_name("IMAGE_TEMPLATE.md").read_text(encoding="utf-8")
    lines=[x for x in spec.splitlines() if x.startswith("- "+q["group"]+".png")]
    if len(lines)!=1:raise ValueError("Cannot locate registered set specification")
    prompt=("Image A is the actual layout reference ONLY. Image B is the approved target identity ONLY. "
            "Replace the person in A with B, preserve the exact camera/layout and identity of B, not A's face. "
            "One character only. Do not draw a report, montage of different people, labels, or 3D completion claims. "
            f"Exactly {cols} columns and {rows} rows, equal square cells, no borders or gutters, native {size}, row-major order: "
            +", ".join(q["cell_order"])+". "+lines[0]+" Neutral diffuse light, plain gray background.")
    with layout.open("rb") as fa,identity.open("rb") as fb:
        import mimetypes
        files=[("image[]",(layout.name,fa,mimetypes.guess_type(layout.name)[0])),
               ("image[]",(identity.name,fb,mimetypes.guess_type(identity.name)[0]))]
        resp=requests.post("https://api.openai.com/v1/images/edits",
            headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"]},
            data={"model":os.environ.get("P251_IMAGE_MODEL","gpt-image-2.5-sunburst"),
                  "prompt":prompt,"size":size,"quality":"high","output_format":"png","n":"1"},
            files=files,timeout=(20,600))
    if not resp.ok:raise RuntimeError("Image API failed HTTP "+str(resp.status_code))
    raw=base64.b64decode(resp.json()["data"][0]["b64_json"],validate=True)
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!="PNG" or im.size!=(cols*512,rows*512):raise ValueError("Unexpected native API output")
        im.verify()
    return raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inbox",type=Path,required=True)
    p.add_argument("--supplemental-layouts",type=Path,help="JSON group -> path,sha256 for actual extra reference images")
    p.add_argument("--api",action="store_true")
    p.add_argument("--ledger",type=Path,default=Path("work/p251-api-attempts.jsonl"))
    p.add_argument("--max-calls",type=int,default=0)
    p.add_argument("request",type=Path);p.add_argument("result",type=Path)
    a=p.parse_args();q=json.loads(a.request.read_text());src,g,good,bad=request_check(q)
    identity=verified(q["identity_reference"])
    layoutref=q.get("layout_reference")
    if not layoutref and a.supplemental_layouts:layoutref=json.loads(a.supplemental_layouts.read_text()).get(g)
    layout=verified(layoutref) if layoutref else None
    candidate=a.inbox/q["character"]/(g+".png")
    if not candidate.exists() and a.api:
        raw=api_sheet(q,layout,identity,a.ledger,a.max_calls)
        candidate.parent.mkdir(parents=True,exist_ok=True)
        with candidate.open("xb") as f:f.write(raw)
    if not candidate.is_file():raise FileNotFoundError("Missing candidate: "+str(candidate))
    r=import_sheet(q,candidate)
    r.update(character=q["character"],group=g,identity_reference_sha256=digest(identity),
             layout_reference_sha256=digest(layout) if layout else None,semantic_review_required=True)
    save(a.result,r)
if __name__=="__main__":main()
