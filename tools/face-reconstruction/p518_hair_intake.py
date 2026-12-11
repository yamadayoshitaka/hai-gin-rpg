"""Character-independent hair image request, PNG registration and source gate."""
import argparse,base64,hashlib,io,json,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
DIRS=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["request","register"])
    a.add_argument("--character",required=True)
    a.add_argument("--out",type=Path,required=True)
    a.add_argument("--sheet",type=Path)
    a.add_argument("--layout",type=Path)
    a.add_argument("--review-only",action="store_true")
    q=a.parse_args()
    assert re.fullmatch(r"[A-Za-z0-9_-]+",q.character)
    root=Path("assets/face-jobs")/q.character
    ident=root/"source.webp";assert ident.is_file(),"registered character original missing"
    identity=sha(ident.read_bytes());out=q.out;out.mkdir(parents=True,exist_ok=True)
    layout={"schema":"hair-10view-png-v2","character":q.character,"identity_sha256":identity,"grid":[2,5],"slots":{n:[i//5,i%5] for i,n in enumerate(DIRS)},"missing":[]}
    if q.mode=="request":
        import shutil
        shutil.copyfile(ident,out/"identity.webp")
        dump(out/"layout.json",layout)
        prompt=("Use the attached registered identity image of "+q.character+" as the only design reference. "
          "Generate HAIR ONLY, including only accessories, buns or braids actually present in the identity image, no face, neck, mannequin or labels. "
          "Same hairstyle, size and orthographic camera scale, uniform green #00FF00 background, no clipping or missing hair. "
          "Exactly two rows of five cells. Top row: front, right-front 45 (opening faces image right), right profile (opening faces image right, exact 90), right-rear 45, back. "
          "Bottom row: left-rear 45, left profile (opening faces image left, exact 90), left-front 45 (opening faces image left), top, bottom. "
          "Check the two profiles face opposite ways and both front diagonals are complete. Do not invent accessories. "
          "Use native PNG, minimum 512 pixels on each cell edge, target 1024 or more. If a sheet cannot meet it, generate individual views; never claim upsampling is native resolution. "
          "Inspect missing material and angles before registration; do not fill genuine hair gaps. Keep source unchanged.")
        (out/"prompt.txt").write_text(prompt)
        print("HAIR_REQUEST_READY",q.character,flush=True);return
    pack=root/"three-sheet-v1/hair-source-v2"
    cfg=json.loads((q.layout or pack/"layout.json").read_text())
    assert cfg["character"]==q.character and cfg["identity_sha256"]==identity,"character identity mismatch"
    assert cfg["schema"]=="hair-10view-png-v2"
    raw=q.sheet.read_bytes() if q.sheet else base64.b64decode("".join(x.read_text().strip() for x in sorted(pack.glob("part-*.b64"))),validate=True)
    assert sha(raw)==cfg["sheet_sha256"],"source checksum mismatch"
    with Image.open(io.BytesIO(raw)) as im:
        assert im.format=="PNG","source must be PNG"
        im.load();img=im.convert("RGB")
    (out/"hair_sheet_original.png").write_bytes(raw)
    rows,cols=cfg["grid"];assert [rows,cols]==[2,5]
    mapped=cfg["slots"];missing=[n for n in DIRS if n not in mapped]
    assert set(mapped)<=set(DIRS) and set(missing)==set(cfg.get("missing",[]))
    cells=[tuple(v) for v in mapped.values()];assert len(cells)==len(set(cells))
    W,H=img.size;slots={};checks={}
    panel=Image.new("RGB",(5*260,2*320),(30,34,39));dr=ImageDraw.Draw(panel)
    for i,n in enumerate(DIRS):
        x=i%5*260;y=i//5*320;dr.text((x+8,y+5),n,fill="white")
        if n not in mapped:
            dr.text((x+8,y+35),"MISSING - NOT MIRRORED",fill=(255,115,95));continue
        row,col=mapped[n];assert 0<=row<rows and 0<=col<cols
        box=(round(col*W/cols),round(row*H/rows),round((col+1)*W/cols),round((row+1)*H/rows))
        original=img.crop(box);rgb=np.asarray(original).copy()
        z=rgb.astype(np.int16);excess=z[:,:,1]-np.maximum(z[:,:,0],z[:,:,2])
        # Pure chroma-key extraction; no GrabCut or inferred hair fill.
        alpha=np.clip((70-excess)*255./52.,0,255).astype(np.uint8)
        rgb[:,:,1]=np.where((alpha>0)&(excess>10),np.minimum(z[:,:,1],np.maximum(z[:,:,0],z[:,:,2])+10),z[:,:,1]).astype(np.uint8)
        mask=alpha>=128;assert mask.sum()>100,n
        y0,x0=np.where(mask);border=bool(mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any())
        rel="hair/"+n+".png";p=out/rel;p.parent.mkdir(exist_ok=True)
        Image.fromarray(np.dstack((rgb,alpha))).save(p)
        rec={"path":rel,"native_size":list(original.size),"sha256":sha(p.read_bytes()),"sheet_cell":[row,col],"native_resolution_pass":min(original.size)>=512,"border_foreground":border,"semantic_approved":False}
        slots["hair/"+n]=rec;checks[n]=rec
        view=Image.open(p);view.thumbnail((240,280));panel.paste(view,(x+(260-view.width)//2,y+24),view)
        dr.text((x+8,y+304),str(original.width)+" x "+str(original.height),fill="white")
    panel.save(out/"hair_registration_review.jpg",quality=94)
    resolution_ok=all(x["native_resolution_pass"] for x in checks.values())
    border_ok=not any(x["border_foreground"] for x in checks.values())
    ready=not missing and resolution_ok and border_ok and not cfg.get("review_only",False)
    report={"character":q.character,"identity_sha256":identity,"source_sha256":sha(raw),"original_size":[W,H],"missing":missing,"resolution_pass":resolution_ok,"border_pass":border_ok,"strict_input_pass":ready,"review_only":not ready,"checks":checks,"rejected_cells":cfg.get("rejected_cells",[])}
    dump(out/"candidate_manifest.json",{"character":q.character,"identity_sha256":identity,"slots":slots,"source_report":report})
    dump(out/"registration_audit.json",report)
    print("HAIR_REGISTERED_CANDIDATE",q.character,len(slots),missing,resolution_ok,border_ok,flush=True)
    assert ready or (q.review_only and len(slots)>=8 and "hair/front" in slots),"strict input gate failed; regenerate missing or low resolution views"
if __name__=="__main__":main()
