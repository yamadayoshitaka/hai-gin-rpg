"""P457 input-first 4K processing; no inferred diagonal masquerades as a source."""
import hashlib, io, json, sys, zipfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw

BASE=Path("assets/face-jobs/lucia")
OUT=Path("work/p457")
VIEWS=("front","left_facing","right_facing","back","top","underside","left_front45","right_front45")
ROLES=("hair_head","bald","groom")
ROWS=[[p+"_"+v for v in VIEWS[:6]] for p in ROLES]+[
["expression_"+v for v in ("neutral","joy","anger","sad","surprise","closed")],
["viseme_"+v for v in ("A_candidate","I_candidate","U_candidate","E_candidate","O_candidate","closed")],
["detail_"+v for v in ("eyes","nose","lips","ears","brow_lashes","ribbon")]]
DIAGONALS=BASE/"p457-diagonals"
SIZE=4096
def sha(b):return hashlib.sha256(b).hexdigest()
def save_audit(a):
    (OUT/"audit.json").write_text(json.dumps(a,indent=2,ensure_ascii=False),encoding="utf8")
def montage(items,path,cols=6,cell=512):
    if not items:return
    canvas=Image.new("RGB",(cols*cell,((len(items)+cols-1)//cols)*(cell+24)),(48,48,48))
    draw=ImageDraw.Draw(canvas)
    for i,(p,n) in enumerate(items):
        with Image.open(p) as im:
            t=ImageOps.contain(im.convert("RGB"),(cell-4,cell-4))
        x=i%cols*cell;y=i//cols*(cell+24)
        canvas.paste(t,(x+(cell-t.width)//2,y));draw.text((x+4,y+cell+3),n,fill="white")
    canvas.save(path,quality=94)
def prepare(name,data,legacy=False,polygon=None):
    with Image.open(io.BytesIO(data)) as im:
        native=im.size;im.load()
        assert im.format=="PNG" and min(native)>=(100 if legacy else 512),(name,native)
        scale=SIZE/max(native)
        dims=tuple(max(1,round(x*scale)) for x in native)
        raw=np.asarray(im.convert("RGB").resize(dims,Image.Resampling.LANCZOS)).copy()
    assert max(raw.shape[:2])==SIZE
    # All chroma/contour decisions are performed AFTER image interpolation.
    cv2.setNumThreads(2)
    # Small edge-preserving filter in 4K pixel units; no hallucinated details.
    rgb=cv2.bilateralFilter(raw,5,12,2)
    for sub in ("source_4k","cutout_4k","masks","png_4k"):
        (OUT/sub).mkdir(exist_ok=True)
    Image.fromarray(rgb).save(OUT/"source_4k"/(name+".jpg"),quality=96,subsampling=0)
    Image.fromarray(rgb).save(OUT/"png_4k"/(name+".png"))
    r,g,b=cv2.split(rgb)
    dominance=g.astype(np.int16)-np.maximum(r,b).astype(np.int16)
    bg=(g>90)&(dominance>36)
    if legacy:
        # P333 non-chroma background; fit from border at 4K.
        border=np.concatenate((rgb[:12].reshape(-1,3),rgb[-12:].reshape(-1,3),rgb[:,:12].reshape(-1,3),rgb[:,-12:].reshape(-1,3)))
        center=np.median(border,axis=0).astype(np.float32)
        delta=np.sqrt(sum((rgb[:,:,i].astype(np.float32)-center[i])**2 for i in range(3)))
        threshold=float(np.clip(np.percentile(np.linalg.norm(border-center,axis=1),70)+12,18,65))
        bg=delta<threshold
        if polygon is not None:
            # Legacy guide polygon is not an independent isolated groom.
            h,w=bg.shape
            seed=np.zeros((h,w),np.uint8)
            cv2.fillPoly(seed,[np.rint(np.array(polygon)*[w-1,h-1]).astype(np.int32)],1)
            bg|=seed==0
    assert .005<float(bg.mean())<.98,(name,"foreground not reliable")
    m=np.uint8(~bg)
    # Suppress isolated keyed fragments. Preserve attached fine hair and
    # do not delete a real lock on aspect ratio alone.
    count,labels,stats,_=cv2.connectedComponentsWithStats(m,8)
    keep=np.ones(count,np.uint8);keep[0]=0
    removed=0;line_removed=0
    unit=max(1.,SIZE/max(native))
    for i in range(1,count):
        x,y,w,h,area=map(int,stats[i])
        thin=min(w,h)<=max(2,round(unit*.65)) and max(w,h)>6*min(w,h)
        tiny=area<max(16,round(5*unit*unit))
        # Require chroma-spill evidence for detached line removal.
        if thin:
            region=labels[y:y+h,x:x+w]==i
            spill=float(np.mean(dominance[y:y+h,x:x+w][region]>12))
        else:spill=0.
        if tiny or (thin and spill>.55):
            keep[i]=0;removed+=area;line_removed+=area if thin else 0
    clean=keep[labels]
    del labels,m
    # Close only very small contour discontinuities in 4K space.
    close=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    clean=(close>0)&~bg
    cut=rgb.copy();cut[~clean]=(65,65,65)
    Image.fromarray(cut).save(OUT/"cutout_4k"/(name+".jpg"),quality=96,subsampling=0)
    Image.fromarray(clean.astype(np.uint8)*255).save(OUT/"masks"/(name+".png"))
    return {"native_size":list(native),"processing_size":list(dims),"source_sha256":sha(data),
            "native_detail_increased":False,"foreground_pixels":int(clean.sum()),
            "isolated_removed_pixels":removed,"detached_chroma_line_removed_pixels":line_removed,
            "semantic_hair_segmentation_verified":False,"legacy_review_only":legacy,"derived_groom":polygon is not None}
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    a={"revision":"P457","status":"failure","releaseApproved":False,"processing_size_long_edge":SIZE,
       "required_views":list(VIEWS),"cells":{},"missing_diagonal_inputs":[],"geometry_executed":False,
       "four_k_is_interpolation_not_native_detail":True,"formal_production_gate_passed":False}
    save_audit(a)
    try:
        with zipfile.ZipFile(BASE/"chroma36-input.zip") as z:
            meta=json.loads(z.read("audit.json"))
            source=z.read("source.png")
            assert sha(source)==meta["source_sha256"]
            a["source_sha256"]=sha(source)
            cells=sorted(meta["cells"],key=lambda x:x["number"])
            assert [x["number"] for x in cells]==list(range(1,37))
            for name,entry in zip(sum(ROWS,[]),cells):
                data=z.read(f"cells/cell_{entry['number']:02d}.png")
                assert sha(data)==entry["sha256"]
                a["cells"][name]=prepare(name,data);save_audit(a)
        manifest=DIAGONALS/"manifest.json"
        records=json.loads(manifest.read_text()).get("cells",{}) if manifest.is_file() else {}
        design=BASE/"design";guide=json.loads((design/"guide.json").read_text())
        sheet_bytes=(design/"lucia_design_sheet.png").read_bytes()
        assert sha(sheet_bytes)==guide["sheet_sha256"],"legacy design sheet hash mismatch"
        assert sha((BASE/"lucia_sheet.png").read_bytes())==guide["source_sha256"],"legacy source hash mismatch"
        a["legacy_reference"]={"source_sha256":guide["source_sha256"],"sheet_sha256":guide["sheet_sha256"],
            "angle_calibration_verified":False,"review_only":True,"groom_mask_is_derived":True}
        panels={x["name"]:x["box"] for x in guide["sheet_cells"] if x["kind"]=="RGB"}
        def legacy_cell(view,role):
            side="left45" if view=="left_front45" else "right45"
            key=("bald_" if role=="bald" else "hair_")+side
            with Image.open(io.BytesIO(sheet_bytes)) as sheet:
                x,y,X,Y=panels[key]
                assert 0<=x<X<=sheet.width and 0<=y<Y<=sheet.height
                crop=sheet.crop((x,y,X,Y)).convert("RGB")
            buf=io.BytesIO();crop.save(buf,format="PNG")
            poly=guide["maps"][key]["mask_polygon"] if role=="groom" else None
            rec=prepare(role+"_"+view,buf.getvalue(),legacy=True,polygon=poly)
            rec.update({"legacy_rgb_panel":key,"legacy_box":panels[key],"independent_groom":False if role=="groom" else None,
                "native_detail_proven":False,"camera_angle_calibrated":False})
            return rec
        seen={v["source_sha256"] for v in a["cells"].values()}
        for view in VIEWS[6:]:
            for role in ROLES:
                name=role+"_"+view;p=DIAGONALS/(name+".png");rec=records.get(name,{})
                if not p.is_file() or rec.get("view")!=view or rec.get("role")!=role or rec.get("reference_sha256")!=a["source_sha256"] or rec.get("independent_reference") is not True or rec.get("reviewed_angle") is not True:
                    a["cells"][name]=legacy_cell(view,role);save_audit(a);continue
                data=p.read_bytes()
                if sha(data)!=rec.get("sha256") or sha(data) in seen:
                    a["missing_diagonal_inputs"].append(name);continue
                seen.add(sha(data));a["cells"][name]=prepare(name,data);save_audit(a)
        a["four_k_intake_complete"]=len(a["cells"])==42 and not a["missing_diagonal_inputs"]
        a["independent_diagonal_groom_complete"]=all(not a["cells"].get("groom_"+v,{}).get("derived_groom",True) for v in VIEWS[6:])
        a["legacy_diagonal_cells"]=[k for k,v in a["cells"].items() if v.get("legacy_review_only")]
        a["geometry_integration_ready"]=a["four_k_intake_complete"] and a["independent_diagonal_groom_complete"] and not a["legacy_diagonal_cells"]
        # Directional source evidence is not equivalent to an actual model test.
        a["source_views_complete"]=[v for v in VIEWS if all(r+"_"+v in a["cells"] for r in ROLES)]
        a["status"]="INPUT_READY_GEOMETRY_NOT_RUN" if a["four_k_intake_complete"] else "BLOCKED_MISSING_DIAGONAL_INPUT"
    except Exception as exc:
        a["error"]=repr(exc);raise
    finally:
        for folder,label,keys in (
            ("source_4k","4k_source",list(a["cells"])),
            ("cutout_4k","cutout",[n for n in a["cells"] if n.startswith(("hair_head_","groom_"))]),
            ("cutout_4k","hair_source",[n for n in a["cells"] if n.startswith("groom_")])):
            paths=[(OUT/folder/(n+".jpg"),n) for n in keys if (OUT/folder/(n+".jpg")).is_file()]
            montage(paths,OUT/("p457_"+label+"_review.jpg"))
        save_audit(a)
    print(json.dumps({k:v for k,v in a.items() if k!="cells"},ensure_ascii=False),flush=True)
    return 0 if a["four_k_intake_complete"] else 2
if __name__=="__main__":sys.exit(main())
