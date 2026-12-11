"""P546: second-pass review of unmapped current ZIP members and low-resolution cells.
Similarity results are proposals, not semantic approvals. No legacy package or donor mesh.
"""
import hashlib, io, json, math, tempfile, zipfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from p545_current_reference_quality import catalog,prepare,run_sr,load,dump,sha
ROOT=Path("assets/face-jobs")
PREV=ROOT/"current-reference-p545"
OUT=Path("work/p546");OUT.mkdir(parents=True,exist_ok=True)
prior=load(PREV/"summary.json")
assert prior["source_scope"]=="today_two_transfer_archives_only"
assert prior["reports_received"]==12
assert prior["totals"]["numeric_pass"]==500
cv2.setNumThreads(2)
archives=catalog()
by_path={a["path"]:(i,a,z,records) for i,(a,z,records) in enumerate(archives)}
def source(c,r):
    i,a,z,records=by_path[r["archive"]]
    rec=records[r["member"]]
    assert rec["character"]==c and rec["status"]=="review" and not rec["approved"]
    b=z.read(r["member"]);assert sha(b)==rec["sha256"]
    with Image.open(io.BytesIO(b)) as im:
        im.load();assert list(im.size)==rec["native_size"]
        return im.convert("RGB"),rec,a,i
def contact(name,items):
    for offset in range(0,len(items),4):
        chunk=items[offset:offset+4]
        board=Image.new("RGB",(1500,((len(chunk)+1)//2)*620),"#252525")
        d=ImageDraw.Draw(board)
        for j,(label,im) in enumerate(chunk):
            x=j%2*750;y=j//2*620
            d.text((x+6,y+6),label,fill="white")
            p=ImageOps.contain(im,(738,586))
            board.paste(p,(x+(750-p.width)//2,y+28))
        board.save(OUT/(name+"-"+str(offset//4)+".jpg"),quality=92)
def gray(im):
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
def best_match(im,patch):
    """Locate a larger, visually similar region; proposal only."""
    a=gray(im);t=gray(patch)
    h,w=t.shape;H,W=a.shape
    if min(h,w)<16 or float(t.std())<5:return None
    # Search in original pixel units, preserving native aspect ratio.
    scales=np.geomspace(max(1.0,64/min(h,w)),min(10.0,W/w,H/h),22) if min(10.0,W/w,H/h)>=max(1.0,64/min(h,w)) else []
    best=None
    for scale in scales:
        tw,th=round(w*scale),round(h*scale)
        if tw>W or th>H or min(tw,th)<64:continue
        q=cv2.resize(t,(tw,th),interpolation=cv2.INTER_CUBIC)
        r=cv2.matchTemplate(a,q,cv2.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv2.minMaxLoc(r)
        if not math.isfinite(score):continue
        if best is None or score>best["score"]:
            best={"score":float(score),"box":[x,y,x+tw,y+th],"native_size":[tw,th]}
    return best
report={"schema":"p546-current-source-second-review-v1","source_scope":"today_two_transfer_archives_only","previous_numeric_pass":500,"previous_mapped":505,"previous_missing":215,"characters":{},"new_semantic_approvals":0,"geometry_approved":0}
all_proposed=0
for c,r in prior["characters"].items():
    if c=="asshi":
        report["characters"][c]={"status":"prior_numeric_review_retained","private_images_persisted":False,"numeric_pass":r["numeric_pass"]}
        continue
    rows=r["unmapped_review_sheets"];eligible=[];held=[];items=[];sheet_records=[]
    # For Garan the additional archive replaces all three stages.
    # Earlier sheets are kept out of the second pass entirely.
    for item in rows:
        i,a,z,records=by_path[item["archive"]]
        if c=="garan" and i==0:
            held.append({"member":item["member"],"reason":"earlier_archive_superseded_by_selected_26"})
            continue
        im,rec,a,i=source(c,item)
        sheet_records.append({"member":item["member"],"archive":item["archive"],"sha256":rec["sha256"],"native_size":list(im.size),"stage":rec["stage"],"state":"visual_mapping_pending"})
        eligible.append((item,im,rec))
        items.append((item["member"]+"  "+str(im.size),im))
    if items:contact(c+"-unmapped",items)
    proposals=[];failed=r["numeric_fail_slots"];review=[]
    # Recover precise prior input bytes from the two permitted ZIPs.
    # Do not change approved earlier numeric results.
    if failed:
        with tempfile.TemporaryDirectory(prefix="p546-") as t:
            root=Path(t);inp=root/"source";inp.mkdir()
            m,rr=prepare(c,inp)
            assert set(failed)<=set(m["slots"])
            for key in failed:
                old=m["slots"][key]
                with Image.open(inp/old["path"]) as pic:patch=pic.convert("RGB")
                matches=[]
                for item,im,rec in eligible:
                    hit=best_match(im,patch)
                    if hit:
                        matches.append({**hit,"archive":item["archive"],"member":item["member"],"member_sha256":rec["sha256"]})
                matches.sort(key=lambda q:q["score"],reverse=True)
                # Do not fabricate a slot mapping from filename alone.
                if matches:
                    candidate=matches[0];candidate["slot"]=key;candidate["previous_native_size"]=old["native_size"]
                    candidate["semantic_review_required"]=True;candidate["accepted_for_geometry"]=False
                    candidate["status"]="similarity_proposal" if candidate["score"]>=0.88 else "weak_similarity_hold"
                    proposals.append(candidate)
                    if candidate["score"]>=0.88:
                        im=next(im for item,im,rec in eligible if item["archive"]==candidate["archive"] and item["member"]==candidate["member"])
                        crop=im.crop(tuple(candidate["box"]))
                        # Compare original crop to candidate in a JPG; numeric-only SR later if approved.
                        pair=Image.new("RGB",(900,430),"#333333");d=ImageDraw.Draw(pair)
                        d.text((8,8),key+" old "+str(patch.size)+" / proposal "+str(crop.size)+" score="+format(candidate["score"],".3f"),fill="white")
                        for j,pic in enumerate([patch,crop]):
                            p=ImageOps.contain(pic,(440,390));pair.paste(p,(j*450+(450-p.width)//2,28))
                        pair.save(OUT/(c+"-"+key.replace("/","-")+"-proposal.jpg"),quality=94)
                        review.append(key)
    # Explicit inventory of missing slots, without treating optional styles as absent by default.
    record={"reviewed_unmapped_sheets":len(eligible),"held_earlier_sheets":len(held),"held":held,"sources":sheet_records,"missing_required":r["missing_nonoptional"],"optional_absence_pending":r["optional_missing_pending_confirmation"],"numeric_fail":failed,"similarity_proposals":proposals,"strong_similarity_proposals":len(review),"numeric_pass_retained":r["numeric_pass"],"additional_approved":0,"identity_source_exists":r["identity_source_exists"]}
    report["characters"][c]=record
    all_proposed+=len(review)
    print("P546_CHARACTER",c,len(eligible),len(held),len(failed),len(review),flush=True)
for _,z,_ in archives:z.close()
report["totals"]={"reviewed_unmapped_sheets":sum(r.get("reviewed_unmapped_sheets",0) for r in report["characters"].values()),"held_earlier_sheets":sum(r.get("held_earlier_sheets",0) for r in report["characters"].values()),"strong_similarity_proposals":all_proposed,"numeric_pass_retained":500,"additional_approved":0}
dump(OUT/"summary.json",report)
dump(ROOT/"current-reference-p546"/"summary.json",report)
print("P546_TOTALS",json.dumps(report["totals"]),flush=True)
