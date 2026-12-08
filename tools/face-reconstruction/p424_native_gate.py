"""P424 production intake gate. A low-resolution contact sheet is a fixed reference; verified native high-resolution edits or their exact crops may be candidates."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
import numpy as np
from PIL import ImageChops

SOURCE=Path("assets/face-jobs/lucia/lucia_green_6x6.webp")
CANDIDATES=Path("assets/face-jobs/lucia/green_native")
OUT=Path("work/p424")
V=("front","left_facing","right_facing","back","top","underside")
ROWS=[[p+"_"+v for v in V] for p in ("hair_head","bald","groom")]+[
["expression_"+v for v in ("neutral","joy","anger","sad","surprise","closed")],
["viseme_"+v for v in ("A_candidate","I_candidate","U_candidate","E_candidate","O_candidate","closed")],
["detail_"+v for v in ("eyes","nose","lips","ears","brow_lashes","ribbon")]]
X=[(3,209),(212,418),(420,626),(629,835),(837,1044),(1047,1252)]
Y=[(4,211),(214,416),(419,630),(633,818),(821,1013),(1015,1220)]
MIN=512
TARGET=1024
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    OUT.mkdir(parents=True,exist_ok=True)
    source_hash=sha(SOURCE)
    manifest=CANDIDATES/"manifest.json"
    try:meta=json.loads(manifest.read_text())
    except (OSError,ValueError):meta={}
    records=meta.get("cells",{})
    result={};requests=[];seen=set()
    for i,row in enumerate(ROWS):
        for j,n in enumerate(row):
            box=[X[j][0],Y[i][0],X[j][1],Y[i][1]]
            native=[box[2]-box[0],box[3]-box[1]]
            p=CANDIDATES/(n+".png");rec=records.get(n,{})
            reasons=[];actual=None
            if not p.is_file():reasons.append("independent_native_file_missing")
            else:
                try:
                    with Image.open(p) as im:
                        im.load();actual=list(im.size)
                        if im.format!="PNG" or min(actual)<MIN:reasons.append("native_dimensions_or_format_invalid")
                        rgb=np.asarray(im.convert("RGB"),dtype=np.int16)
                        if rgb.std()<5:reasons.append("blank_or_low_variance")
                    digest=sha(p)
                    if digest in seen:reasons.append("duplicate_image")
                    seen.add(digest)
                    if rec.get("sha256")!=digest:reasons.append("file_hash_mismatch")
                    if rec.get("generated_native_size")!=actual:reasons.append("native_generation_size_unverified")
                except (OSError,ValueError):reasons.append("image_decode_failed")
            if meta.get("reference_sha256")!=source_hash:reasons.append("reference_hash_unverified")
            if rec.get("origin") not in ("chatgpt_images_reference_edit","chatgpt_images_reference_edit_sheet_crop") or rec.get("resampled") is not False or not rec.get("generation_evidence") or rec.get("reference_sha256")!=source_hash or rec.get("reference_box")!=box:reasons.append("reference_locked_edit_provenance_unverified")
            if rec.get("origin")=="chatgpt_images_reference_edit_sheet_crop":
                try:
                    rel=Path(rec["generated_sheet_path"])
                    if rel.is_absolute() or ".." in rel.parts:raise ValueError("unsafe sheet path")
                    parent=CANDIDATES/rel
                    if sha(parent)!=rec["generated_sheet_sha256"]:raise ValueError("sheet hash mismatch")
                    with Image.open(parent) as src,Image.open(p) as cell:
                        crop_box=tuple(rec["generated_sheet_crop_box"])
                        x0,y0,x1,y1=crop_box
                        if not (0<=x0<x1<=src.width and 0<=y0<y1<=src.height):raise ValueError("crop outside parent")
                        crop=src.crop(crop_box).convert("RGB")
                        if crop.size!=cell.size or ImageChops.difference(crop,cell.convert("RGB")).getbbox() is not None:raise ValueError("crop not exact native pixels")
                except (OSError,ValueError,KeyError,TypeError):reasons.append("native_sheet_crop_unverified")
            review=rec.get("review",{})
            for k in ("identity","angle_or_pose","anatomy","foreground","native_detail","cross_view_consistency"):
                if review.get(k) is not True:reasons.append("content_review_"+k+"_missing")
            result[n]={"reference_box":box,"reference_native_size":native,"actual_candidate_size":actual,"accepted":not reasons,"reasons":reasons}
            if reasons:requests.append({"id":n,"reference_sha256":source_hash,"reference_box":box,"reference_native_size":native,"minimum_native_px":MIN,"target_native_px":TARGET,"origin":"chatgpt_images_reference_edit","method":"edit the approved full sheet first; if insufficient native dimensions edit only the source cell or small group with its original pixels attached; do not redesign","background":"solid non-conflicting chroma key, no shadow, retain all hair tips","reasons":reasons})
    allowed=not requests and len(result)==36
    report={"revision":"P424","source_sha256":source_hash,"manifest_sha256":sha(manifest) if manifest.is_file() else None,"minimum_native_px":MIN,"target_native_px":TARGET,"generation_allowed":allowed,"accepted_cells":sum(v["accepted"] for v in result.values()),"required_cells":36,"cells":result,"provenance_note":"Dimensions alone cannot prove independently generated detail; generation evidence and content review are separately required."}
    (OUT/"audit.json").write_text(json.dumps(report,indent=2))
    (OUT/"image_requests.json").write_text(json.dumps({"provider":"chatgpt_images","api_calls":0,"reference_sha256":source_hash,"reference_path":str(SOURCE),"strategy":"approved_sheet_then_reference_locked_high_detail_edit","target_full_sheet_min_px_excluding_gutters":6144,"requests":requests},indent=2))
    print("P424_NATIVE_GATE="+json.dumps({k:v for k,v in report.items() if k!="cells"}),flush=True)
    return allowed
if __name__=="__main__":sys.exit(0 if check() else 2)
